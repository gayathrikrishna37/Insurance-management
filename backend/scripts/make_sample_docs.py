"""Generates the demo knowledge base into backend/sample_docs/.

    cd backend
    .venv\\Scripts\\python scripts\\make_sample_docs.py

    sample_docs/
    ├── manifest.json   # one entry per file: title, doc_type, plan (or null = all plans), version
    ├── plans/          # one "policy wording" DOCX per demo plan (from the plan's real covered/exclusions/ages
    │                   #   in the database + waiting rules + everyday "Common situations")
    └── guides/         # general guides as DOCX and PDF (text in sample_content.py)

No prices are mentioned anywhere. Waiting periods are written from the waiting_rules table so the documents
match the Python hard rules. PDFs are written with our tiny simple_pdf.py (no extra library).
"""
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "import app..." works

from docx import Document  # noqa: E402
from docx.enum.text import WD_BREAK  # noqa: E402

from app.core.database import SessionLocal  # noqa: E402
from app.services.assistant import service as assistant_service  # noqa: E402
from app.services.policy import service as policy_service  # noqa: E402
from sample_content import COMMON_SITUATIONS, GUIDES  # noqa: E402
from simple_pdf import SimplePdf  # noqa: E402

OUT_DIR = Path(__file__).resolve().parents[1] / "sample_docs"
PLANS_DIR = OUT_DIR / "plans"
GUIDES_DIR = OUT_DIR / "guides"
VERSION = "1.0"

# Plain-English explanation + everyday examples for each catalogue bullet (keys = the plan's real bullets)
EXPLAIN = {
    # --- Family Health Shield ---
    "Hospitalisation & ICU charges": (
        "We pay for in-patient treatment when an insured person is admitted to hospital for at least 24 "
        "consecutive hours on a doctor's advice: room, nursing, ICU, surgeon and doctor fees, medicines, "
        "blood, oxygen, operation theatre and diagnostic tests during the stay. Everyday examples: dengue "
        "fever, malaria, typhoid, pneumonia, food poisoning with dehydration, a fractured arm or leg after a "
        "fall, appendix removal, or a heart attack."),
    "Pre (60 days) and post (90 days) hospital expenses": (
        "Doctor consultations, tests and medicines for the same illness in the 60 days before admission and "
        "the 90 days after discharge are covered, provided the hospitalisation claim itself is payable. "
        "Example: the blood tests that confirmed dengue before admission and follow-up visits after discharge."),
    "Day-care procedures": (
        "Treatments that need less than 24 hours in hospital because of modern technology are covered as if "
        "they were a hospitalisation. Examples: cataract surgery, chemotherapy, dialysis, removal of kidney "
        "stones (lithotripsy), tonsil removal and some fracture reductions. Cataract surgery is subject to its "
        "specific waiting period."),
    "Ambulance up to ₹3,000": (
        "Road ambulance charges to reach the hospital in an emergency, or to move to a better-equipped "
        "hospital, are paid up to ₹3,000 per hospitalisation."),
    "Annual health check-up": "One preventive health check-up for each adult insured person every policy year.",
    # --- Senior Citizen Care ---
    "Cataract and knee replacement": (
        "Cataract surgery (per eye) and knee or hip joint replacement surgery are covered after their specific "
        "waiting period is over (see Waiting periods). A replacement needed because of an accident, such as "
        "a fall that breaks the hip, is not subject to that waiting period."),
    "Domiciliary treatment": (
        "Treatment at home for more than 3 days is covered when the patient cannot be moved to hospital or no "
        "hospital bed is available, and a doctor confirms this in writing."),
    "AYUSH treatment": (
        "In-patient Ayurveda, Yoga and Naturopathy, Unani, Siddha and Homeopathy treatment in a government "
        "recognised hospital is covered up to the sum insured."),
    # --- Critical Illness Care ---
    "Lump-sum payout on diagnosis": (
        "On the first diagnosis of one of the 32 listed critical illnesses we pay the full sum insured as one "
        "lump sum, whatever the actual hospital bills are. The person must survive 30 days after diagnosis. "
        "This plan does NOT pay ordinary hospital bills: a hospital stay for dengue, typhoid or a fracture is "
        "not a critical illness and is not covered by this plan."),
    "Cancer, heart attack, stroke, kidney failure": (
        "Listed illnesses include: cancer of specified severity, first heart attack, stroke with permanent "
        "symptoms, kidney failure needing regular dialysis, major organ or bone-marrow transplant, open heart "
        "bypass surgery, permanent paralysis of limbs, multiple sclerosis, blindness and deafness."),
    "Second medical opinion": "A free second opinion from a specialist panel once per illness, without visiting a doctor in person.",
    # --- Term Life Secure ---
    "Death benefit to nominee": (
        "If the life assured dies during the policy term from illness or accident, the sum insured is paid "
        "to the nominee. Examples: death after a heart attack, cancer, or a road accident."),
    "Terminal illness benefit": (
        "If doctors certify that the life assured has a terminal illness and is expected to live less than "
        "12 months, the death benefit is paid early and the policy ends."),
    "Tax benefit under Section 80C": "Premiums may qualify for income-tax deduction under Section 80C as per current tax law.",
    # --- Comprehensive Car Cover ---
    "Accident and fire damage": (
        "Repair or replacement of parts after an accident or fire: a collision with another vehicle, hitting "
        "a divider or pole, the car rolling over, or an engine fire. Depreciation applies to plastic and "
        "rubber parts."),
    "Theft of the vehicle": (
        "If the whole car is stolen and not found, we pay its insured declared value. Report the theft to the "
        "police (FIR) within 24 hours and to us immediately."),
    "Third-party injury & property damage": (
        "Legal liability if your car injures or kills another person, or damages someone else's property, "
        "for example hitting a pedestrian, a scooter or a shop wall."),
    "Natural calamities": (
        "Damage caused by flood, cyclone, storm, hailstorm, landslide or earthquake, for example a car "
        "submerged in flood water or crushed by a falling tree during a storm."),
    "24x7 roadside assistance": (
        "Help on the road at any hour: flat tyre change, battery jump-start, fuel delivery, key lock-out and "
        "towing to the nearest garage up to 50 km."),
    # --- Two-Wheeler Protect ---
    "Accident damage": (
        "Repair of your scooter or motorcycle after an accident: skidding on a wet road, a collision with a "
        "car, or falling into a pothole."),
    "Theft": (
        "If your bike or scooter is stolen and not recovered within 60 days, we pay its insured declared "
        "value. Example: the bike was stolen from outside your office or home. File a police FIR within 24 "
        "hours and keep both keys."),
    "Third-party liability": "Legal liability for injury to other people or damage to their property caused by your two-wheeler.",
    "Personal accident cover for rider": (
        "Compensation if the owner-rider dies or is permanently disabled in an accident while riding the "
        "insured two-wheeler. Pillion riders are not covered."),
    # --- Home Protect Plus ---
    "Fire and lightning": (
        "Damage to the building and contents caused by fire or lightning, for example a short-circuit fire, a "
        "kitchen fire or an LPG cylinder explosion."),
    "Burglary and theft": (
        "Loss of contents after a burglary with forced and violent entry into the home, for example a broken "
        "lock or window. Examples: stolen television, laptop or jewellery kept in a locked cupboard. Report to "
        "the police within 24 hours."),
    "Flood, storm and earthquake": (
        "Damage from flood, inundation, storm, cyclone, earthquake and landslide, for example flood water "
        "entering the ground floor or a roof blown off in a cyclone."),
    "Home contents up to ₹5 lakh": "Furniture, appliances, electronics and clothing are covered up to ₹5 lakh in total.",
    # --- Global Travel Guard ---
    "Emergency medical treatment abroad": (
        "Hospital and doctor bills for a sudden illness or injury during an international trip. Examples: food "
        "poisoning in Bangkok, dengue while in Singapore, a fractured ankle while sightseeing in Paris."),
    "Trip cancellation & delay": (
        "Non-refundable bookings are paid if the trip is cancelled because of death or serious illness of the "
        "traveller or a close family member, or a natural disaster at the destination. A flight delay of more "
        "than 12 hours pays for meals and hotel stay."),
    "Loss of passport & baggage": (
        "Costs of getting a duplicate passport, and compensation if checked-in baggage is permanently lost by "
        "the airline. Baggage delayed by more than 12 hours pays for essential items."),
    "Emergency evacuation": "Medical evacuation to the nearest suitable hospital or back to India when a doctor advises it.",
}

EXCLUSION_EXPLAIN = {
    "Cosmetic or dental treatment": (
        "Cosmetic or aesthetic treatment is not covered: cosmetic surgery, nose job, liposuction, hair "
        "transplant, botox, skin lightening. Dental treatment such as fillings, root canal, braces or teeth "
        "whitening is not covered unless it needs hospitalisation because of an accident."),
    "Pre-existing diseases in first 2 years": (
        "Pre-existing diseases (conditions you had, or were diagnosed with, before the policy started, such as "
        "diabetes or high blood pressure) are not covered until the pre-existing disease waiting period is over."),
    "Pre-existing diseases in first year": (
        "Pre-existing diseases are not covered until the pre-existing disease waiting period is over."),
    "Self-inflicted injuries": "Intentional self-injury or attempted suicide is not covered.",
    "Experimental treatments": "Unproven or experimental treatments and stem-cell therapy (except approved bone-marrow transplants) are not covered.",
    "20% co-payment on every claim": (
        "This is a condition rather than an exclusion: you pay 20% of every approved claim yourself and we pay "
        "the remaining 80%."),
    "Cosmetic treatment": "Cosmetic surgery, hearing aids, spectacles and contact lenses are not covered.",
    "Illness diagnosed within 90 days of purchase": (
        "Any critical illness first diagnosed, or showing symptoms, within 90 days of the policy start date is "
        "not covered."),
    "HIV/AIDS": "Illness related to HIV or AIDS is not covered.",
    "Illness due to substance abuse": "Illness caused by alcohol or drug abuse is not covered.",
    "Suicide within the first year": "If the life assured dies by suicide within 12 months of the start date, only 80% of premiums paid are refunded.",
    "Death due to hazardous sports": "Death while taking part in skydiving, mountaineering, scuba diving, motor racing or similar hazardous sports is not covered.",
    "No maturity benefit": "Nothing is paid if the life assured survives the policy term.",
    "Driving without a valid licence": "Any loss while the vehicle is driven by a person without a valid driving licence is not covered.",
    "Drunk driving": "Any loss while the driver or rider is under the influence of alcohol or drugs is not covered.",
    "Normal wear and tear": "Worn tyres, brake pads, clutch plates and ageing of parts are not covered.",
    "Mechanical breakdown": (
        "Mechanical or electrical breakdown not caused by an accident is not covered, for example engine failure "
        "or a gearbox fault during normal driving. Theft of accessories alone (music system, wheels) without the "
        "car being stolen is also not covered."),
    "Racing or speed testing": "Damage while racing, speed testing or stunt riding is not covered.",
    "Consequential losses": (
        "Losses that follow from damage are not covered, for example engine damage from riding through deep "
        "water, or loss of income while the bike is being repaired. Theft of a helmet or accessories alone is "
        "not covered."),
    "Intentional damage": (
        "Damage caused on purpose is not covered. Gradual damage such as water seepage, dampness and cracks "
        "caused by lack of maintenance is also not covered."),
    "War and nuclear risks": "Loss caused by war, terrorism-related military action or nuclear radiation is not covered.",
    "Unoccupied property beyond 60 days": (
        "If the home is left empty for more than 60 days in a row, burglary and theft are not covered. Theft by "
        "household staff or family members, or items that simply went missing without forced entry, is not covered."),
    "Travel against medical advice": "Claims arising from travelling when a doctor advised against it are not covered.",
    "Adventure sports": "Injury while scuba diving, bungee jumping, skiing, paragliding or other adventure sports is not covered.",
    "Pre-existing conditions": "Treatment of a medical condition that existed before the trip started is not covered, except life-threatening emergencies up to a limited amount.",
}

# Who is covered + claim conditions per category
WHO = {
    "Health": ("The proposer must be aged {min_age}-{max_age} at entry. The members insured are those listed on "
               "the policy schedule (the 'members' count): the proposer, spouse, dependent children aged 91 days "
               "to 25 years and dependent parents. A person who is not listed on the schedule is not covered."),
    "Life": ("The life assured must be aged {min_age}-{max_age} at entry. Only the person named as life assured is "
             "covered; the benefit is paid to the nominee."),
    "Motor": ("The vehicle named in the schedule, owned by the policyholder (aged {min_age}-{max_age}). Any driver "
              "with a valid licence and the owner's permission may drive it. Personal use only; use as a taxi or for "
              "delivery is not covered."),
    "Home": ("The home at the address in the schedule. Owners are covered for the building and contents; tenants for "
             "contents only. Policyholder age {min_age}-{max_age}."),
    "Travel": ("The travellers named in the schedule, aged {min_age}-{max_age}, on international trips of up to 30 "
               "days. Travel within India and treatment in India after returning are not covered."),
}
CLAIMS = {
    "Health": ("Tell us within 24 hours of an emergency admission, or 48 hours before a planned admission. At network "
               "hospitals treatment is cashless; otherwise pay and claim reimbursement within 30 days of discharge with "
               "the discharge summary, final bill, payment receipts, investigation reports and prescriptions."),
    "Life": ("The nominee submits the claim form, death certificate, the nominee's ID proof, the policy number and, for "
             "illness, the medical records. For accidents, the police FIR and post-mortem report are also required."),
    "Motor": ("Inform us immediately and before any repair. Do not move the vehicle from the accident site unless safe. "
              "Submit the claim form, driving licence, registration certificate, repair estimate and photos; for theft "
              "or third-party injury, the police FIR."),
    "Home": ("Inform us within 7 days (24 hours for burglary, after informing the police). Keep damaged items for "
             "inspection and submit photos, purchase bills, the FIR for theft, and a repair estimate."),
    "Travel": ("Call the 24x7 assistance line before taking treatment where possible. Submit bills, medical reports, "
               "boarding passes, the airline's Property Irregularity Report for baggage, and a police report for theft."),
}
OVERVIEW_EXTRA = {
    "Health": "This document explains in simple words what the plan pays for, when cover starts and what is excluded.",
    "Life": "Life cover pays a fixed amount; it does not pay hospital bills.",
    "Motor": "Cover applies only while the vehicle is used for personal purposes in India.",
    "Home": "Cover applies to the insured address only.",
    "Travel": "Cover starts when you leave India and ends when you return or after 30 days, whichever is earlier.",
}


def slug(name: str) -> str:
    return "-".join("".join(c.lower() if c.isalnum() else " " for c in name).split())


def page_break(doc: Document) -> None:
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def waiting_text(rules) -> list[str]:
    if not rules:
        return ["This plan has no waiting period: cover starts on the policy start date shown in the schedule."]
    lines = []
    for r in sorted(rules, key=lambda r: r.days):
        if r.rule_name == "general":
            lines.append(f"General waiting period ({r.days} days): no illness is covered in the first {r.days} days "
                         f"after the policy start date. Accidents are covered from day one."
                         if r.accident_exempt else f"General waiting period: {r.days} days from the start date.")
        elif r.rule_name == "pre-existing":
            lines.append(f"Pre-existing diseases ({r.days} days, about {round(r.days / 365)} years): any condition "
                         "diagnosed or treated before the policy started, such as diabetes, high blood pressure or "
                         "asthma, is covered only after this period of continuous cover.")
        else:
            label = r.rule_name.replace("-", " ")
            lines.append(f"{label.capitalize()} ({r.days} days, about {round(r.days / 365)} years): treatment for "
                         f"{label} is covered only after {r.days} days of continuous cover, even if planned earlier.")
    lines.append("Waiting periods restart if the policy is not renewed on time; they do not restart on a timely renewal.")
    return lines


def make_plan_doc(policy, rules) -> Path:
    doc = Document()
    doc.add_heading(f"{policy.name} - Policy Wording", 0)

    doc.add_heading("Overview", 1)
    doc.add_paragraph(f"{policy.description} {OVERVIEW_EXTRA.get(policy.category, '')}")

    doc.add_heading("What is covered", 1)
    for item in policy.covered:
        doc.add_heading(item, 2)
        doc.add_paragraph(EXPLAIN.get(item, item))

    page_break(doc)
    doc.add_heading("Waiting periods", 1)
    for line in waiting_text(rules):
        doc.add_paragraph(line)

    doc.add_heading("Exclusions", 1)
    doc.add_paragraph("The following are not covered under this plan:")
    for item in policy.exclusions:
        doc.add_paragraph(f"{item}: {EXCLUSION_EXPLAIN.get(item, item)}")
    if policy.category == "Health":
        doc.add_paragraph("Outpatient treatment that does not need hospitalisation is not covered, for example a "
                          "routine doctor visit for a cold or a pharmacy bill. Weight-loss surgery and infertility "
                          "treatment are not covered.")

    doc.add_heading("Who is covered", 1)
    doc.add_paragraph(WHO[policy.category].format(min_age=policy.min_age, max_age=policy.max_age))

    page_break(doc)
    doc.add_heading("Common situations", 1)
    doc.add_paragraph("Everyday examples of how this policy applies:")
    for line in COMMON_SITUATIONS.get(policy.name, []):
        doc.add_paragraph(line, style="List Bullet")

    doc.add_heading("Claim conditions", 1)
    doc.add_paragraph(CLAIMS[policy.category])
    doc.add_paragraph("Every claim is assessed against this policy wording. Approval is never guaranteed in advance.")

    path = PLANS_DIR / f"{slug(policy.name).replace('-', '_')}_policy_wording.docx"
    doc.save(path)
    return path


def make_guide(guide: dict) -> Path:
    """Writes one guide as DOCX (Heading 1 sections, bullet style for "- " lines) or PDF (numbered headings)."""
    path = GUIDES_DIR / guide["file"]
    if path.suffix == ".pdf":
        pdf = SimplePdf(guide["title"])
        for number, (heading, paragraphs) in enumerate(guide["sections"], start=1):
            pdf.heading(f"{number}. {heading}")  # numbered, so the PDF reader recognises it as a section
            for text in paragraphs:
                if text.startswith("- "):
                    pdf.bullets([text[2:]])
                else:
                    pdf.paragraph(text)
        pdf.save(path)
        return path

    doc = Document()
    doc.add_heading(guide["title"], 0)
    for heading, paragraphs in guide["sections"]:
        doc.add_heading(heading, 1)
        for text in paragraphs:
            if text.startswith("- "):
                doc.add_paragraph(text[2:], style="List Bullet")
            else:
                doc.add_paragraph(text)
    doc.save(path)
    return path


def main() -> None:
    # Start clean, so files removed from the content do not linger
    for folder in (PLANS_DIR, GUIDES_DIR):
        shutil.rmtree(folder, ignore_errors=True)
        folder.mkdir(parents=True)
    for old in OUT_DIR.glob("*.docx"):  # files from the earlier flat layout
        old.unlink()

    manifest = []
    with SessionLocal() as db:
        for policy in policy_service.list_policies(db, only_active=False):
            path = make_plan_doc(policy, assistant_service.list_waiting_rules(db, policy.id))
            manifest.append({"file": f"plans/{path.name}", "title": f"{policy.name} - Policy Wording",
                             "doc_type": "policy_wording", "plan": policy.name, "version": VERSION})
            print("created", manifest[-1]["file"])
    for guide in GUIDES:
        path = make_guide(guide)
        manifest.append({"file": f"guides/{path.name}", "title": guide["title"], "doc_type": guide["doc_type"],
                         "plan": guide["plan"], "version": VERSION})
        print("created", manifest[-1]["file"])
    (OUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"manifest.json: {len(manifest)} documents")


if __name__ == "__main__":
    main()
