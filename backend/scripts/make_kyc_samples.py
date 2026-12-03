"""Creates SPECIMEN identity documents for testing the KYC check (fake data, clearly marked, never real IDs).

    cd backend
    .venv\\Scripts\\python scripts\\make_kyc_samples.py

Writes text PDFs to sample_docs/kyc/. They are made for the seeded demo client ("Demo Client", age 34):
  pass_demo_client_pan.pdf       ID proof that should be APPROVED for any plan bought by the demo client with age 34
  pass_demo_client_aadhaar.pdf   same, as an Aadhaar card (the number has a valid Verhoeff checksum)
  pass_demo_client_rc.pdf        vehicle RC for Motor plans, owner Demo Client
  fail_other_person_pan.pdf      a different person's name           -> REJECTED (name does not match the profile)
  fail_bad_aadhaar_number.pdf    Aadhaar with a wrong checksum digit   -> REJECTED
  fail_expired_licence.pdf       driving licence that expired in 2024 -> REJECTED
  pass_alice_bob_pan.pdf / pass_alice_bob_aadhaar.pdf / pass_alice_bob_rc.pdf
                                 for a test account registered as "Alice Bob" who enters age 31 when buying
pass_demo_client_pan_photo.png (a PNG "photo" of a specimen card, for testing the AI image reading) is kept in the
same folder; it was made once with a headless Edge screenshot of an HTML card and is not created by this script.
Also usable from code: make_id_pdf(...) returns the PDF bytes (used by tests/smoke_test.py).
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from simple_pdf import SimplePdf  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "sample_docs" / "kyc"
SPECIMEN = "SPECIMEN - FOR SOFTWARE TESTING ONLY - NOT A REAL DOCUMENT"


def make_id_pdf(kind: str, name: str, dob: str = "", number: str = "", expiry: str = "") -> bytes:
    """kind: 'pan', 'aadhaar', 'licence' or 'rc'. Dates as DD/MM/YYYY like on Indian documents."""
    titles = {"pan": "INCOME TAX DEPARTMENT - PERMANENT ACCOUNT NUMBER CARD",
              "aadhaar": "AADHAAR - UNIQUE IDENTIFICATION",
              "licence": "DRIVING LICENCE - TRANSPORT DEPARTMENT",
              "rc": "CERTIFICATE OF REGISTRATION (VEHICLE RC)"}
    pdf = SimplePdf(titles[kind])
    pdf.paragraph(SPECIMEN)
    if kind == "rc":
        pdf.paragraph(f"Registration No: {number}")
        pdf.paragraph(f"Registered Owner: {name}")
        pdf.paragraph("Vehicle Class: Motor Car (LMV)   Maker: Specimen Motors   Fuel: Petrol")
        pdf.paragraph(f"Registration Valid Upto: {expiry}")
    else:
        pdf.paragraph(f"Name: {name}")
        pdf.paragraph(f"Date of Birth: {dob}")
        label = {"pan": "Permanent Account Number", "aadhaar": "Aadhaar No", "licence": "Licence No"}[kind]
        pdf.paragraph(f"{label}: {number}")
        if expiry:
            pdf.paragraph(f"Valid Till: {expiry}")
    with tempfile.TemporaryDirectory() as folder:  # SimplePdf writes to a file; we return the bytes
        path = Path(folder) / "doc.pdf"
        pdf.save(path)
        return path.read_bytes()


SAMPLES = {
    "pass_demo_client_pan.pdf": dict(kind="pan", name="DEMO CLIENT", dob="15/06/1992", number="ABCPD1234K"),
    "pass_demo_client_aadhaar.pdf": dict(kind="aadhaar", name="Demo Client", dob="15/06/1992", number="2345 6789 0124"),
    "pass_demo_client_rc.pdf": dict(kind="rc", name="DEMO CLIENT", number="KA 01 AB 1234", expiry="10/03/2038"),
    "fail_other_person_pan.pdf": dict(kind="pan", name="ANITA SHARMA", dob="15/06/1992", number="BCDPS5678L"),
    "fail_bad_aadhaar_number.pdf": dict(kind="aadhaar", name="Demo Client", dob="15/06/1992", number="2345 6789 0125"),
    "fail_expired_licence.pdf": dict(kind="licence", name="Demo Client", dob="15/06/1992",
                                     number="KA01 20101234567", expiry="14/06/2024"),
    # For a self-registered test account named "Alice Bob" (enter age 31 when buying: born 10 Apr 1995)
    "pass_alice_bob_pan.pdf": dict(kind="pan", name="ALICE BOB", dob="10/04/1995", number="ABCPB4321K"),
    "pass_alice_bob_aadhaar.pdf": dict(kind="aadhaar", name="Alice Bob", dob="10/04/1995", number="8765 4321 0988"),
    "pass_alice_bob_rc.pdf": dict(kind="rc", name="ALICE BOB", number="KA 05 MN 4321", expiry="22/08/2039"),
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, fields in SAMPLES.items():
        (OUT / filename).write_bytes(make_id_pdf(**fields))
        print(f"  wrote sample_docs/kyc/{filename}")
