"""Creates SPECIMEN claim documents for testing the AI claim assessment (fake data, clearly marked).

    cd backend
    .venv\\Scripts\\python scripts\\make_claim_samples.py

Dates are relative to TODAY (the incident is 5 days ago), so run this again before a demo on another day.
Writes text PDFs to sample_docs/claims/, made for the seeded demo client (client@demo.com):

Health - Family Health Shield (the older policy, 3 members): "My mother was hospitalised with dengue"
  -> in the claim form choose "Hospitalisation", person "Kamala Client" (Mother), incident date = 5 days ago,
     amount 45000, and upload:
  health_hospital_bill.pdf          bill box     total Rs. 42,500 -> approved for Rs. 42,500 (bill total)
  health_discharge_summary.pdf      medical box  dengue fever, admitted 3 days
  health_bill_wrong_patient.pdf     use instead of the bill above -> names another patient -> sent to the admin

Motor - Comprehensive Car Cover: "Another car hit mine at a signal"
  -> choose "Accident damage to the vehicle", incident date = 5 days ago, amount 38000, and upload:
  motor_repair_estimate.pdf         bill box     total Rs. 36,800
  motor_police_report.pdf           report box   accident report for KA01AB1234

Motor - for a self-registered "Alice Bob" account (KYC samples pass_alice_bob_*.pdf) with a new Motor policy:
  -> choose "Accident damage to the vehicle", incident date = TODAY, amount 38000, and upload:
  alice_bob_motor_repair_estimate.pdf  bill box    total Rs. 37,500, dated today, vehicle KA05MN4321
  alice_bob_motor_police_report.pdf    report box  accident report dated today
Also usable from code: make_claim_pdf(...) returns the PDF bytes (used by tests/smoke_test.py).
"""
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simple_pdf import SimplePdf  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "sample_docs" / "claims"
SPECIMEN = "SPECIMEN - FOR SOFTWARE TESTING ONLY - NOT A REAL DOCUMENT"


def make_claim_pdf(title: str, lines: list[str], items: list[str] | None = None) -> bytes:
    """A simple one-page document: title, specimen notice, 'Label: value' lines and optional bullet items."""
    pdf = SimplePdf(title)
    pdf.paragraph(SPECIMEN)
    for line in lines:
        pdf.paragraph(line)
    if items:
        pdf.bullets(items)
    with tempfile.TemporaryDirectory() as folder:  # SimplePdf writes to a file; we return the bytes
        path = Path(folder) / "doc.pdf"
        pdf.save(path)
        return path.read_bytes()


def hospital_bill(patient: str, admitted: date, total: int) -> bytes:
    return make_claim_pdf("CITY CARE HOSPITAL - FINAL HOSPITAL BILL", [
        "City Care Hospital, MG Road, Bengaluru",
        f"Bill No: CCH/{admitted:%y%m}/4471    Bill Date: {admitted + timedelta(days=3):%d/%m/%Y}",
        f"Patient Name: {patient}",
        f"Admission: {admitted:%d/%m/%Y}    Discharge: {admitted + timedelta(days=3):%d/%m/%Y}",
    ], [f"Room charges (3 days): Rs. {round(total * 0.3):,}", f"Doctor and nursing fees: Rs. {round(total * 0.25):,}",
        f"Medicines and consumables: Rs. {round(total * 0.25):,}",
        f"Laboratory tests: Rs. {total - round(total * 0.3) - 2 * round(total * 0.25):,}",
        f"GRAND TOTAL (net payable): Rs. {total:,}"])


def discharge_summary(patient: str, admitted: date, diagnosis: str) -> bytes:
    return make_claim_pdf("CITY CARE HOSPITAL - DISCHARGE SUMMARY", [
        f"Patient Name: {patient}    Age: 61    Sex: F",
        f"Date of Admission: {admitted:%d/%m/%Y}    Date of Discharge: {admitted + timedelta(days=3):%d/%m/%Y}",
        f"Final Diagnosis: {diagnosis}",
        "Treatment: IV fluids, platelet monitoring, antipyretics. Admitted as in-patient for 3 days (72 hours).",
        "Condition at discharge: stable. Follow up after 7 days. Dr. S. Menon, MD (General Medicine)",
    ])


def repair_estimate(owner: str, incident: date, total: int, vehicle: str = "KA01AB1234", days_after: int = 1) -> bytes:
    return make_claim_pdf("SPECIMEN MOTORS AUTHORISED SERVICE - REPAIR ESTIMATE", [
        f"Estimate No: SM/EST/{incident:%y%m%d}    Date: {incident + timedelta(days=days_after):%d/%m/%Y}",
        f"Customer: {owner}    Vehicle: {vehicle} (Hatchback, Petrol)",
    ], ["Front bumper replacement: Rs. 14,500", "Bonnet denting and painting: Rs. 9,800",
        "Right headlamp assembly: Rs. 8,200", f"Labour: Rs. {total - 32500:,}", f"TOTAL ESTIMATE: Rs. {total:,}"])


def police_report(owner: str, incident: date, vehicle: str = "KA01AB1234") -> bytes:
    return make_claim_pdf("TRAFFIC POLICE - ACCIDENT REPORT", [
        f"Report No: TP/ACC/{incident:%Y}/0921    Police Station: Indiranagar Traffic PS",
        f"Date of Accident: {incident:%d/%m/%Y}    Time: 18:40    Place: 100 Feet Road signal, Indiranagar",
        f"Complainant / Owner: {owner}    Vehicle: {vehicle}",
        "Details: The complainant's car was hit from behind by a two-wheeler while waiting at the signal. "
        "Damage to the front bumper, bonnet and right headlamp after being pushed into the car ahead. No injuries.",
    ])


def samples(today: date) -> dict[str, bytes]:
    incident = today - timedelta(days=5)
    return {
        "health_hospital_bill.pdf": hospital_bill("Mrs. Kamala Client", incident, 42500),
        "health_discharge_summary.pdf": discharge_summary("Mrs. Kamala Client", incident, "Dengue fever (NS1 positive)"),
        "health_bill_wrong_patient.pdf": hospital_bill("Mr. Ravi Rao", incident, 42500),
        "motor_repair_estimate.pdf": repair_estimate("Demo Client", incident, 36800),
        "motor_police_report.pdf": police_report("Demo Client", incident),
        # For a self-registered "Alice Bob" account with a NEW Motor policy (the KYC RC is KA 05 MN 4321):
        # the accident happened TODAY, so it is on/after the policy start date.
        "alice_bob_motor_repair_estimate.pdf": repair_estimate("Alice Bob", today, 37500, "KA05MN4321", days_after=0),
        "alice_bob_motor_police_report.pdf": police_report("Alice Bob", today, "KA05MN4321"),
    }


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, content in samples(date.today()).items():
        (OUT / filename).write_bytes(content)
        print(f"  wrote sample_docs/claims/{filename}")
    print(f"  incident date to use in the claim form: {date.today() - timedelta(days=5):%d %b %Y}")
