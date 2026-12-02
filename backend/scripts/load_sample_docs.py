"""Loads every document listed in backend/sample_docs/manifest.json into the knowledge base, through the SAME
service function the admin upload endpoint uses (extract -> chunk -> embed -> store).

    cd backend
    .venv\\Scripts\\python scripts\\load_sample_docs.py

Needs: the demo database running, Ollama running with nomic-embed-text.
manifest.json says, for each file: title, doc_type, plan (the plan's name, or null = applies to all plans), version.
Running it again replaces the earlier copies (no duplicates).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "import app..." works

from fastapi import HTTPException  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.core.security import CurrentUser  # noqa: E402
from app.services.assistant import service as assistant_service  # noqa: E402
from app.services.policy import service as policy_service  # noqa: E402
from app.services.user import service as user_service  # noqa: E402

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "sample_docs"


def main() -> int:
    manifest_path = SAMPLE_DIR / "manifest.json"
    if not manifest_path.exists():
        print("sample_docs/manifest.json not found - run scripts/make_sample_docs.py first.")
        return 1
    if not assistant_service.init_storage():
        print("Assistant storage (pgvector) is not available - is the demo database running?")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    with SessionLocal() as db:
        admin_ids = user_service.get_admin_ids(db)
        if not admin_ids:
            print("No admin user found - run seed.py first.")
            return 1
        loader = CurrentUser(id=admin_ids[0], role="admin", name="Sample docs loader")
        plans = {p.name.lower(): p for p in policy_service.list_policies(db, only_active=False)}
        existing = {(d.title.lower(), d.plan_id): d.id for d in assistant_service.list_documents(db)}

        loaded = failed = 0
        for entry in manifest:
            path = SAMPLE_DIR / entry["file"]
            plan_id = None
            if entry["plan"]:
                plan = plans.get(entry["plan"].lower())
                if plan is None:
                    print(f"  WARN  {entry['file']}: no plan named '{entry['plan']}' - skipped")
                    continue
                plan_id = plan.id
            if not path.exists():
                print(f"  WARN  {entry['file']}: file missing - skipped")
                continue
            if (entry["title"].lower(), plan_id) in existing:  # re-running: replace the earlier copy
                assistant_service.delete_document(db, loader, existing[(entry["title"].lower(), plan_id)])
            try:
                doc = assistant_service.add_document(
                    db, loader, filename=path.name, content=path.read_bytes(), title=entry["title"],
                    plan_id=plan_id, doc_type=entry["doc_type"], version=entry.get("version", "1.0"))
            except HTTPException as exc:
                print(f"  FAIL  {entry['file']}: {exc.detail}")
                return 1
            ok = doc.status == "READY"
            loaded += ok
            failed += not ok
            note = doc.error or ("; ".join(doc.warnings) if doc.warnings else "")
            print(f"  {'OK  ' if ok else 'FAIL'}  {entry['file']:52} -> {doc.plan_name or 'All plans':22} "
                  f"pages={doc.pages} chunks={doc.chunk_count} {note}")
    print(f"Loaded {loaded} documents, {failed} failed.")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
