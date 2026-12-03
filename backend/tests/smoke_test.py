"""End-to-end smoke test against the RUNNING backend (http://localhost:8000).
Run from the backend folder after `python seed.py --reset`, `python scripts/load_sample_docs.py` and starting uvicorn:
    python tests/smoke_test.py
Assistant (Policy Help) AI checks are skipped with a message if Ollama / Azure / pgvector are not available.
"""
import json
import random
import sys
import urllib.error
import urllib.request
import uuid
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from make_kyc_samples import make_id_pdf  # noqa: E402  (specimen ID documents for the KYC check)
from make_claim_samples import discharge_summary, hospital_bill  # noqa: E402  (specimen claim documents)

BASE = "http://localhost:8000/api"
PASSED = 0


def call(method, path, body=None, token=None, expect=200, raw=None, content_type="application/json"):
    global PASSED
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(BASE + path, method=method, data=data)
    req.add_header("Content-Type", content_type)
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as res:
            status, payload, ctype = res.status, res.read(), res.headers.get("Content-Type", "")
    except urllib.error.HTTPError as err:
        status, payload, ctype = err.code, err.read(), err.headers.get("Content-Type", "")
    result = json.loads(payload) if payload and "json" in ctype else payload
    assert status == expect, f"{method} {path}: expected {expect}, got {status}: {result}"
    PASSED += 1
    print(f"  OK  {method:6} {path:48} -> {status}")
    return result


def multipart(files):
    """Build a multipart/form-data body by hand: files = [(filename, content_type, bytes)]."""
    boundary = uuid.uuid4().hex
    parts = b""
    for name, ctype, content in files:
        parts += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"files\"; filename=\"{name}\"\r\n"
                  f"Content-Type: {ctype}\r\n\r\n").encode() + content + b"\r\n"
    return parts + f"--{boundary}--\r\n".encode(), f"multipart/form-data; boundary={boundary}"


def form_data(fields, file):
    """multipart/form-data with text fields + one file in the field "file": file = (filename, content_type, bytes)."""
    boundary = uuid.uuid4().hex
    body = b""
    for name, value in fields.items():
        body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode()
    filename, ctype, content = file
    body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\n"
             f"Content-Type: {ctype}\r\n\r\n").encode() + content + b"\r\n"
    return body + f"--{boundary}--\r\n".encode(), f"multipart/form-data; boundary={boundary}"


def named_files(files):
    """multipart/form-data with one file per form field: files = {field: (filename, content_type, bytes)}."""
    boundary = uuid.uuid4().hex
    body = b""
    for field, (filename, ctype, content) in files.items():
        body += (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{filename}\"\r\n"
                 f"Content-Type: {ctype}\r\n\r\n").encode() + content + b"\r\n"
    return body + f"--{boundary}--\r\n".encode(), f"multipart/form-data; boundary={boundary}"


def probe(method, path, body=None, token=None):
    """Like call() but does not assert or count: used to see whether the assistant/AI is available."""
    req = urllib.request.Request(BASE + path, method=method, data=json.dumps(body).encode() if body else None)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=120) as res:
            return res.status, json.loads(res.read() or b"null")
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read() or b"null")


def check_coverage_shape(result, allowed_purchase_ids):
    assert isinstance(result["answer"], str) and result["answer"], result  # the chat answer comes first
    assert isinstance(result["key_points"], list) and isinstance(result["next_steps"], list), result
    assert isinstance(result["results"], list) and result["disclaimer"], result
    for citation in result["sources"]:
        assert citation["document"] and isinstance(citation["page"], int), citation
    for answer in result["results"]:
        assert answer["purchase_id"] in allowed_purchase_ids, f"someone else's policy in the answer: {answer}"
        assert answer["verdict"] in ("likely_covered", "not_covered", "unclear"), answer
        assert isinstance(answer["reason"], str) and answer["reason"], answer
        assert isinstance(answer["relevant"], bool), answer
        for citation in answer["citations"]:
            assert citation["document"] and isinstance(citation["page"], int), citation


def ai_claim_checks(demo, admin):
    """A basic claim with correct documents is approved by the AI; the admin can still override it."""
    print("Claim service - AI assessment of a basic claim (gpt-4.1-mini reads the documents)")
    incident = date.today() - timedelta(days=5)
    health = min((p for p in call("GET", "/purchases/my", token=demo)
                  if p["status"] == "ACTIVE" and p["policy_name"] == "Family Health Shield"), key=lambda p: p["start_date"])
    claim = call("POST", "/claims", {
        "purchase_id": health["id"], "claim_type": "hospitalisation", "amount": 45000, "incident_date": str(incident),
        "description": "My mother had high fever and was admitted to hospital for 3 days with dengue.",
        "claimant_name": "Demo Client", "affected_relation": "Mother", "affected_name": "Kamala Client"}, demo, expect=201)
    for kind, pdf in (("bill", hospital_bill("Mrs. Kamala Client", incident, 42500)),
                      ("medical", discharge_summary("Mrs. Kamala Client", incident, "Dengue fever (NS1 positive)"))):
        body, ctype = multipart([(f"{kind}.pdf", "application/pdf", pdf)])
        call("POST", f"/claims/{claim['id']}/documents?kind={kind}", raw=body, content_type=ctype, token=demo)
    assessed = call("POST", f"/claims/{claim['id']}/assess", token=demo)
    checks = {c["name"]: c["result"] for c in assessed["assessment"]["checks"]}
    assert assessed["status"] == "APPROVED" and assessed["decided_by"] == "AI", (assessed["status"], checks)
    assert assessed["approved_amount"] == 42500, assessed  # min(claimed, bill total, cover left), by Python
    overridden = call("PATCH", f"/claims/{claim['id']}/decision",
                      {"status": "REJECTED", "admin_remarks": "Smoke test override"}, admin)
    assert overridden["decided_by"] == "ADMIN" and overridden["approved_amount"] is None, overridden


def assistant_checks(admin, new_client):
    print("Assistant service (Policy Help) - roles")
    call("GET", "/assistant/documents", expect=401)
    call("GET", "/assistant/documents", token=new_client, expect=403)
    call("POST", "/assistant/reindex", token=new_client, expect=403)
    call("POST", "/assistant/coverage-check", {"situation": "I broke my arm in a fall"}, expect=401)
    call("POST", "/assistant/coverage-check", {"situation": "I broke my arm in a fall"}, admin, expect=403)

    status, detail = probe("GET", "/assistant/documents", token=admin)
    if status == 503:
        print(f"  SKIPPED other assistant checks: {detail.get('detail')}")
        return
    print("Assistant service - validation (no AI needed)")
    call("GET", "/assistant/documents", token=admin)
    body, ctype = form_data({"title": "Bad file", "doc_type": "faq"}, ("notes.txt", "text/plain", b"hello"))
    call("POST", "/assistant/documents", raw=body, content_type=ctype, token=admin, expect=400)
    body, ctype = form_data({"title": "Fake PDF", "doc_type": "faq"}, ("fake.pdf", "application/pdf", b"not a pdf"))
    call("POST", "/assistant/documents", raw=body, content_type=ctype, token=admin, expect=400)
    call("POST", "/assistant/coverage-check", {"situation": "short"}, new_client, expect=422)
    empty = call("POST", "/assistant/coverage-check", {"situation": "I was hospitalised with a fever"}, new_client)
    assert empty["results"] == [] and empty["message"], empty  # this test client has no active policy left

    demo = call("POST", "/users/login", {"email": "client@demo.com", "password": "client123"})["access_token"]
    status, detail = probe("POST", "/assistant/coverage-check", {"situation": "My mother was hospitalised for dengue"}, demo)
    if status == 503:
        print(f"  SKIPPED AI checks (Ollama / Azure not reachable): {detail.get('detail')}")
        return
    print("Assistant service - AI checks (Ollama embeddings + Azure chat model)")
    demo_ids = {p["id"] for p in call("GET", "/purchases/my", token=demo)}
    result = call("POST", "/assistant/coverage-check", {"situation": "My mother was hospitalised for dengue"}, demo)
    check_coverage_shape(result, demo_ids)
    assert result["results"], result
    # Follow-up question with the earlier conversation ("history")
    history = [{"role": "user", "content": "My mother was hospitalised for dengue"},
               {"role": "assistant", "content": result["answer"]}]
    follow_up = call("POST", "/assistant/coverage-check",
                     {"situation": "what about my father, he needs a knee replacement?", "history": history}, demo)
    check_coverage_shape(follow_up, demo_ids)
    call("POST", "/assistant/coverage-check", {"situation": "Is my claim covered?",
                                               "history": [{"role": "robot", "content": "x"}]}, demo, expect=422)
    priya =call("POST", "/users/login", {"email": "priya@example.com", "password": "client123"})["access_token"]
    priya_ids = {p["id"] for p in call("GET", "/purchases/my", token=priya)}
    result = call("POST", "/assistant/coverage-check", {"situation": "My car was hit by a truck"}, priya)
    check_coverage_shape(result, priya_ids)  # only her own policies...
    assert not {a["purchase_id"] for a in result["results"]} & demo_ids  # ...never the demo client's
    hits = call("POST", "/assistant/search", {"query": "hospitalised for dengue"}, admin)
    assert hits and all(h["document_title"] for h in hits), hits
    call("POST", "/assistant/search", {"query": "dengue"}, demo, expect=403)
    ai_claim_checks(demo, admin)
    sample = Path(__file__).resolve().parents[1] / "sample_docs" / "guides" / "faq.docx"
    if sample.exists():
        body, ctype = form_data({"title": "Smoke test FAQ", "doc_type": "faq", "version": "0.1"},
                                (sample.name, "application/octet-stream", sample.read_bytes()))
        doc = call("POST", "/assistant/documents", raw=body, content_type=ctype, token=admin, expect=201)
        assert doc["status"] == "READY" and doc["chunk_count"] > 0, doc
        call("DELETE", f"/assistant/documents/{doc['id']}", token=admin, expect=204)


def main():
    print("Public endpoints (no login)")
    policies = call("GET", "/policies/public")
    health = next(p for p in policies if p["name"] == "Family Health Shield")
    call("GET", f"/policies/public/{health['id']}")
    quote = call("POST", f"/policies/{health['id']}/quote", {"age": 40, "members": 3})
    assert quote["total_premium"] > quote["base_premium"], quote
    call("POST", f"/policies/{health['id']}/quote", {"age": 90}, expect=400)  # outside age range
    call("GET", "/policies", expect=401)  # private list needs login

    print("User service")
    email = f"test{random.randint(1000, 99999)}@demo.com"
    call("POST", "/users/register", {"full_name": "Test User", "email": email, "password": "secret123"}, expect=201)
    call("POST", "/users/register", {"full_name": "Test User", "email": email, "password": "secret123"}, expect=409)
    call("POST", "/users/login", {"email": email, "password": "wrong"}, expect=401)
    client = call("POST", "/users/login", {"email": email, "password": "secret123"})["access_token"]
    admin = call("POST", "/users/login", {"email": "admin@insurance.com", "password": "admin123"})["access_token"]
    call("PUT", "/users/me/password", {"current_password": "nope", "new_password": "secret456"}, client, expect=400)
    call("PUT", "/users/me/password", {"current_password": "secret123", "new_password": "secret456"}, client, expect=204)
    client = call("POST", "/users/login", {"email": email, "password": "secret456"})["access_token"]
    me = call("GET", "/users/me", token=client)
    call("GET", "/users", token=client, expect=403)
    call("GET", f"/users/{me['id']}", token=admin)

    print("Purchase + Payment services")
    purchase = call("POST", "/purchases", {"policy_id": health["id"], "age": 40, "members": 3,
                                           "nominee_name": "Asha User", "nominee_relation": "Spouse"}, client, expect=201)
    assert purchase["premium"] == quote["total_premium"] and purchase["policy_number"].startswith("SL-"), purchase
    assert purchase["status"] == "PENDING_VERIFICATION", purchase
    call("POST", "/payments", {"purchase_id": purchase["id"], "method": "UPI", "upi_id": "test@okbank"},
         client, expect=400)  # documents must be verified before payment

    print("KYC document verification (AI reads, Python checks; admin override if the AI is offline)")
    body, ctype = named_files({"id_proof": ("virus.png", "image/png", b"MZ not an image")})
    call("POST", f"/purchases/{purchase['id']}/documents", raw=body, content_type=ctype, token=client, expect=400)
    birth = date.today().replace(year=date.today().year - 38, day=1)  # family cover: holder 38, eldest member 40
    pan = make_id_pdf("pan", "TEST USER", f"{birth:%d/%m/%Y}", "ABCPU1234K")
    body, ctype = named_files({"id_proof": ("pan.pdf", "application/pdf", pan)})
    kyc = call("POST", f"/purchases/{purchase['id']}/documents", raw=body, content_type=ctype, token=client)
    assert kyc["decision"] in ("APPROVED", "MANUAL_REVIEW"), kyc  # MANUAL_REVIEW = AI model offline
    if kyc["decision"] == "MANUAL_REVIEW":
        print(f"  (AI document check unavailable: {kyc['reasons']} - approving as admin)")
    call("GET", "/purchases/verifications", token=client, expect=403)
    assert any(v["purchase_id"] == purchase["id"] for v in call("GET", "/purchases/verifications", token=admin))
    call("PATCH", f"/purchases/{purchase['id']}/verification", {"decision": "REJECTED"}, admin, expect=400)  # reason
    kyc = call("PATCH", f"/purchases/{purchase['id']}/verification", {"decision": "APPROVED"}, admin)
    assert kyc["purchase_status"] == "PENDING_PAYMENT" and kyc["decided_by"] == "ADMIN", kyc
    kyc_doc = kyc["documents"][0]["id"]
    call("GET", f"/purchases/documents/{kyc_doc}/download", token=client)
    priya = call("POST", "/users/login", {"email": "priya@example.com", "password": "client123"})["access_token"]
    call("GET", f"/purchases/documents/{kyc_doc}/download", token=priya, expect=404)  # not her purchase

    print("Payment service")
    failed = call("POST", "/payments", {"purchase_id": purchase["id"], "method": "CARD", "card_last4": "0002"},
                  client, expect=201)
    assert failed["status"] == "FAILED", failed
    call("POST", "/payments", {"purchase_id": purchase["id"], "method": "UPI"}, client, expect=422)  # missing UPI id
    payment = call("POST", "/payments", {"purchase_id": purchase["id"], "method": "UPI", "upi_id": "test@okbank"},
                   client, expect=201)
    assert payment["status"] == "SUCCESS", payment
    call("POST", "/payments", {"purchase_id": purchase["id"], "method": "CARD", "card_last4": "4242"}, client, expect=400)
    active = call("GET", "/purchases/my", token=client)[0]
    assert active["status"] == "ACTIVE" and active["end_date"], active
    call("POST", f"/purchases/{active['id']}/renew", token=client, expect=400)  # too early to renew

    print("Claim service (AI assessment, admin decides unclear claims and can override)")
    today = str(date.today())
    types = call("GET", "/claims/types", token=client)
    assert "hospitalisation" in {t["key"] for t in types["by_category"]["Health"]}, types
    new_claim = {"purchase_id": active["id"], "claim_type": "hospitalisation", "amount": 20000, "incident_date": today,
                 "description": "Hospital visit after an accident", "claimant_name": "Test User",
                 "affected_relation": "Spouse", "affected_name": "Asha User"}
    call("POST", "/claims", {**new_claim, "claim_type": "theft"}, client, expect=400)  # not a Health claim type
    call("POST", "/claims", {**new_claim, "affected_name": None}, client, expect=400)  # who was affected?
    claim = call("POST", "/claims", new_claim, client, expect=201)
    body, ctype = multipart([("bill.pdf", "application/pdf", b"%PDF-1.4 demo"), ("photo.png", "image/png", b"\x89PNG demo")])
    claim = call("POST", f"/claims/{claim['id']}/documents?kind=bill", raw=body, content_type=ctype, token=client)
    assert len(claim["documents"]) == 2 and claim["documents"][0]["kind"] == "bill", claim
    body, ctype = multipart([("virus.exe", "application/octet-stream", b"MZ")])
    call("POST", f"/claims/{claim['id']}/documents", raw=body, content_type=ctype, token=client, expect=400)
    call("POST", f"/claims/{claim['id']}/assess", token=client, expect=400)  # medical documents missing
    body, ctype = multipart([("summary.pdf", "application/pdf", b"%PDF-1.4 demo")])
    call("POST", f"/claims/{claim['id']}/documents?kind=medical", raw=body, content_type=ctype, token=client)
    call("POST", f"/claims/{claim['id']}/assess", token=admin, expect=403)  # only the owner submits
    # The fake PDFs have no text and the policy started today (waiting period): never auto-approved
    assessed = call("POST", f"/claims/{claim['id']}/assess", token=client)
    assert assessed["status"] in ("REJECTED", "UNDER_REVIEW") and assessed["assessment"], assessed
    call("POST", f"/claims/{claim['id']}/assess", token=client, expect=400)  # only once
    doc_id = claim["documents"][0]["id"]
    call("GET", f"/claims/documents/{doc_id}/download", token=admin)
    other = call("POST", "/users/login", {"email": "priya@example.com", "password": "client123"})["access_token"]
    call("GET", f"/claims/documents/{doc_id}/download", token=other, expect=404)  # not her claim
    call("PATCH", f"/claims/{claim['id']}/decision", {"status": "REJECTED"}, admin, expect=400)  # reason required
    decided = call("PATCH", f"/claims/{claim['id']}/decision",  # admin decides / overrides the AI
                   {"status": "APPROVED", "approved_amount": 15000, "admin_remarks": "Partial: deductible"}, admin)
    assert decided["approved_amount"] == 15000 and decided["decided_by"] == "ADMIN", decided
    settled = call("PATCH", f"/claims/{claim['id']}/settle", token=admin)
    assert settled["status"] == "SETTLED" and settled["settled_at"], settled
    call("PATCH", f"/claims/{claim['id']}/decision", {"status": "REJECTED", "admin_remarks": "x"}, admin, expect=400)

    print("Notification service (notifications, tickets, activity)")
    assert call("GET", "/notifications/unread-count", token=client)["count"] >= 4
    call("PATCH", "/notifications/read-all", token=client, expect=204)
    assert call("GET", "/notifications/unread-count", token=client)["count"] == 0
    ticket = call("POST", "/notifications/tickets", {"category": "Payment", "subject": "Need my receipt",
                                                      "message": "Please help me find my payment receipt."}, client, expect=201)
    call("GET", "/notifications/tickets", token=client, expect=403)
    call("PATCH", f"/notifications/tickets/{ticket['id']}/reply", {"reply": "Download it from Payment History.",
                                                                    "close": True}, admin)
    assert call("GET", "/notifications/tickets/my", token=client)[0]["status"] == "CLOSED"
    assert len(call("GET", "/notifications/activity", token=admin)) > 5

    print("Admin reports, filters, refund")
    payments_summary = call("GET", "/payments/summary", token=admin)
    assert len(payments_summary["monthly"]) == 6, payments_summary
    assert call("GET", "/purchases/stats", token=admin)["by_category"]
    assert len(call("GET", "/claims/stats", token=admin)["monthly"]) == 6
    assert len(call("GET", f"/purchases?user_id={me['id']}", token=admin)) == 1
    call("GET", f"/payments?user_id={me['id']}", token=admin)
    call("GET", f"/claims?user_id={me['id']}", token=admin)
    call("PATCH", f"/payments/{payment['id']}/refund", token=admin)

    print("Renewal (seeded demo client policy expires within 30 days)")
    demo = call("POST", "/users/login", {"email": "client@demo.com", "password": "client123"})["access_token"]
    # The demo client has two Family Health Shield policies: renew the one that expires first
    due = min((p for p in call("GET", "/purchases/my", token=demo)
               if p["status"] == "ACTIVE" and p["policy_name"] == "Family Health Shield"), key=lambda p: p["end_date"])
    renewal = call("POST", f"/purchases/{due['id']}/renew", token=demo, expect=201)
    assert renewal["renewed_from_id"] == due["id"]
    call("POST", f"/purchases/{due['id']}/renew", token=demo, expect=409)  # only one renewal
    paid = call("POST", "/payments", {"purchase_id": renewal["id"], "method": "NETBANKING", "bank": "SBI"}, demo, expect=201)
    renewed = next(p for p in call("GET", "/purchases/my", token=demo) if p["id"] == renewal["id"])
    assert renewed["start_date"] > due["end_date"] or renewed["start_date"] == due["end_date"], renewed
    assert paid["status"] == "SUCCESS"

    assistant_checks(admin, client)

    print(f"\nAll {PASSED} backend checks passed.")


if __name__ == "__main__":
    main()
