"""Creates demo data: admin, clients, policies and ~6 months of realistic history.

    python seed.py           # add demo data if the database is empty
    python seed.py --reset   # DELETE everything and start fresh (needed after table changes)
"""
import random
import shutil
import sys
import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.main import app  # noqa: F401  (imports all models so tables are known)
from app.services.assistant import service as assistant_service
from app.services.assistant.models import WaitingRule
from app.services.claim.models import Claim
from app.services.notification.models import ActivityLog, Notification, SupportTicket
from app.services.payment.models import Payment
from app.services.policy.models import Policy
from app.services.policy.service import calculate_quote
from app.services.purchase.models import Purchase
from app.services.purchase.service import add_months
from app.services.user.models import User

random.seed(7)  # same "random" history every time
NOW = datetime.now(timezone.utc)
TODAY = date.today()

ADMIN = {"full_name": "System Admin", "email": "admin@insurance.com", "password": "admin123"}
DEMO_CLIENT = {"full_name": "Demo Client", "email": "client@demo.com", "password": "client123",
               "phone": "9876543210", "address": "12 Demo Street, Bengaluru"}
OTHER_CLIENTS = ["Priya Sharma", "Arjun Mehta", "Ananya Iyer", "Rahul Verma", "Sneha Kapoor", "Vikram Rao"]

POLICIES = [
    dict(name="Family Health Shield", category="Health", coverage_amount=500000, premium=12000, duration_months=12,
         min_age=18, max_age=65, description="Cashless hospitalisation cover for you and your family across 8,000+ network hospitals.",
         covered=["Hospitalisation & ICU charges", "Pre (60 days) and post (90 days) hospital expenses",
                  "Day-care procedures", "Ambulance up to ₹3,000", "Annual health check-up"],
         exclusions=["Cosmetic or dental treatment", "Pre-existing diseases in first 2 years",
                     "Self-inflicted injuries", "Experimental treatments"]),
    dict(name="Senior Citizen Care", category="Health", coverage_amount=300000, premium=18000, duration_months=12,
         min_age=60, max_age=80, description="Health cover designed for people aged 60 and above, with no medical test up to 70.",
         covered=["Hospitalisation & ICU charges", "Cataract and knee replacement", "Domiciliary treatment",
                  "AYUSH treatment"],
         exclusions=["20% co-payment on every claim", "Pre-existing diseases in first year", "Cosmetic treatment"]),
    dict(name="Critical Illness Care", category="Health", coverage_amount=1000000, premium=8000, duration_months=12,
         min_age=18, max_age=65, description="Lump-sum payout on diagnosis of any of 32 listed critical illnesses.",
         covered=["Lump-sum payout on diagnosis", "Cancer, heart attack, stroke, kidney failure", "Second medical opinion"],
         exclusions=["Illness diagnosed within 90 days of purchase", "HIV/AIDS", "Illness due to substance abuse"]),
    dict(name="Term Life Secure", category="Life", coverage_amount=5000000, premium=9000, duration_months=120,
         min_age=18, max_age=60, description="Pure life cover that protects your family's future at a low premium.",
         covered=["Death benefit to nominee", "Terminal illness benefit", "Tax benefit under Section 80C"],
         exclusions=["Suicide within the first year", "Death due to hazardous sports", "No maturity benefit"]),
    dict(name="Comprehensive Car Cover", category="Motor", coverage_amount=800000, premium=15000, duration_months=12,
         min_age=18, max_age=75, description="Own damage plus third-party liability for private cars, with 24x7 roadside assistance.",
         covered=["Accident and fire damage", "Theft of the vehicle", "Third-party injury & property damage",
                  "Natural calamities", "24x7 roadside assistance"],
         exclusions=["Driving without a valid licence", "Drunk driving", "Normal wear and tear", "Mechanical breakdown"]),
    dict(name="Two-Wheeler Protect", category="Motor", coverage_amount=100000, premium=2500, duration_months=12,
         min_age=18, max_age=75, description="Affordable cover for scooters and motorcycles.",
         covered=["Accident damage", "Theft", "Third-party liability", "Personal accident cover for rider"],
         exclusions=["Racing or speed testing", "Drunk driving", "Consequential losses"]),
    dict(name="Home Protect Plus", category="Home", coverage_amount=2000000, premium=6000, duration_months=12,
         min_age=21, max_age=80, description="Protects your home structure and belongings against fire, theft and floods.",
         covered=["Fire and lightning", "Burglary and theft", "Flood, storm and earthquake", "Home contents up to ₹5 lakh"],
         exclusions=["Intentional damage", "War and nuclear risks", "Unoccupied property beyond 60 days"]),
    dict(name="Global Travel Guard", category="Travel", coverage_amount=300000, premium=2500, duration_months=1,
         min_age=1, max_age=75, description="Medical emergencies, lost baggage and trip cancellation cover for international trips.",
         covered=["Emergency medical treatment abroad", "Trip cancellation & delay", "Loss of passport & baggage",
                  "Emergency evacuation"],
         exclusions=["Travel against medical advice", "Adventure sports", "Pre-existing conditions"]),
]

# Waiting periods for health plans (days). Checked in Python by the assistant's apply_hard_rules.
# (rule_name, days, accident_exempt) — accidents skip the general 30-day wait.
HEALTH_WAITING_RULES = [("general", 30, True), ("joint-replacement", 730, False), ("cataract", 730, False),
                        ("hernia", 730, False), ("pre-existing", 1095, False)]

RELATIONS = ["Spouse", "Father", "Mother", "Son", "Daughter", "Brother", "Sister"]
METHODS = [("CARD", "Card •••• 4242"), ("UPI", "UPI user@okbank"), ("NETBANKING", "Net banking · HDFC Bank")]


def days_ago(days: int, hour: int = 11) -> datetime:
    return (NOW - timedelta(days=days)).replace(hour=hour, minute=random.randint(0, 59))


def make_user(db, data, role="client"):
    data = dict(data)
    user = User(role=role, password_hash=hash_password(data.pop("password")), **data)
    db.add(user)
    db.flush()
    return user


def buy(db, user, policy, days_back, age, status="ACTIVE", members=1, method=None):
    """Create a purchase (and its payment) as if it happened `days_back` days ago."""
    quote = calculate_quote(policy, age, members)
    created = days_ago(days_back)
    p = Purchase(
        user_id=user.id, policy_id=policy.id, policy_name=policy.name, category=policy.category,
        premium=quote["total_premium"], coverage_amount=quote["coverage_amount"],
        duration_months=policy.duration_months, insured_age=age, members=quote["members"],
        nominee_name=f"{random.choice(['Asha', 'Ravi', 'Meera', 'Kiran', 'Nisha'])} {user.full_name.split()[-1]}",
        nominee_relation=random.choice(RELATIONS), status=status, created_at=created,
    )
    db.add(p)
    db.flush()
    p.policy_number = f"SL-{created.year}-{p.id:06d}"
    if status in ("ACTIVE", "EXPIRED", "CANCELLED"):
        p.start_date = created.date()
        p.end_date = add_months(p.start_date, policy.duration_months) - timedelta(days=1)
        if p.end_date < TODAY and status == "ACTIVE":
            p.status = "EXPIRED"
        m, detail = method or random.choice(METHODS)
        db.add(Payment(
            purchase_id=p.id, user_id=user.id, policy_name=p.policy_name, policy_number=p.policy_number,
            amount=p.premium, method=m, method_detail=detail,
            status="REFUNDED" if status == "CANCELLED" else "SUCCESS",
            transaction_id=f"TXN-{uuid.uuid4().hex[:12].upper()}", created_at=created,
        ))
    return p


SEED_CLAIM_TYPES = {"Health": "hospitalisation", "Motor": "accident_damage", "Home": "fire",
                    "Travel": "medical_emergency", "Life": "critical_illness"}


def claim(db, user, purchase, days_back, amount, status, approved=None, remarks=None, description=None):
    created = days_ago(days_back, hour=15)
    c = Claim(
        user_id=user.id, purchase_id=purchase.id, policy_name=purchase.policy_name,
        policy_number=purchase.policy_number, amount=amount, incident_date=(created - timedelta(days=3)).date(),
        description=description or "Hospitalised after a sudden illness; bills and discharge summary attached.",
        status=status, created_at=created, approved_amount=approved, admin_remarks=remarks,
        claimant_name=user.full_name, claimant_phone=user.phone, affected_name=user.full_name, affected_relation="Self",
        claim_type=SEED_CLAIM_TYPES.get(purchase.category, "other"),
        decided_by="ADMIN" if status in ("APPROVED", "REJECTED", "SETTLED") else None,  # history from before the AI
    )
    if status in ("UNDER_REVIEW", "APPROVED", "REJECTED", "SETTLED"):
        c.reviewed_at = created + timedelta(days=1)
    if status in ("APPROVED", "REJECTED", "SETTLED"):
        c.decided_at = created + timedelta(days=3)
    if status == "SETTLED":
        c.settled_at = created + timedelta(days=5)
    db.add(c)
    db.flush()
    return c


def seed(db):
    admin = make_user(db, ADMIN, role="admin")
    demo = make_user(db, DEMO_CLIENT)
    others = [
        make_user(db, {"full_name": n, "email": f"{n.split()[0].lower()}@example.com", "password": "client123",
                       "phone": f"98{random.randint(10000000, 99999999)}"})
        for n in OTHER_CLIENTS
    ]
    policies = [Policy(**p) for p in POLICIES]
    db.add_all(policies)
    db.flush()
    by_name = {p.name: p for p in policies}

    # --- Demo client: a renewal due soon, an active car policy, a pending purchase, claims ---
    health = buy(db, demo, by_name["Family Health Shield"], days_back=355, age=34, members=3,
                 method=("CARD", "Card •••• 4242"))
    car = buy(db, demo, by_name["Comprehensive Car Cover"], days_back=40, age=34, method=("UPI", "UPI demo@okbank"))
    buy(db, demo, by_name["Global Travel Guard"], days_back=120, age=34)  # expired travel policy
    buy(db, demo, by_name["Home Protect Plus"], days_back=1, age=34, status="PENDING_PAYMENT")
    claim(db, demo, health, 150, 42000, "SETTLED", approved=38500, remarks="Room rent above eligible limit deducted.")
    claim(db, demo, car, 5, 18000, "UNDER_REVIEW", description="Rear bumper damaged in a parking accident.")

    # --- Other clients: spread purchases over the last 6 months for the charts ---
    # 18 purchases, one every ~9 days going back ~5.5 months, so every month has sales
    for slot in range(18):
        user = others[slot % len(others)]
        policy = random.choice(policies)
        age = random.randint(max(policy.min_age, 25), min(policy.max_age, 62))
        buy(db, user, policy, days_back=slot * 9 + random.randint(1, 8), age=age)
    buy(db, others[5], by_name["Family Health Shield"], 0, 36, members=2)  # a sale today
    buy(db, others[4], by_name["Global Travel Guard"], 0, 31)
    p1 = buy(db, others[0], by_name["Family Health Shield"], 60, 29)
    p2 = buy(db, others[1], by_name["Comprehensive Car Cover"], 90, 41)
    p3 = buy(db, others[2], by_name["Critical Illness Care"], 130, 38)
    p4 = buy(db, others[3], by_name["Home Protect Plus"], 75, 45)
    buy(db, others[4], by_name["Two-Wheeler Protect"], 20, 27, status="CANCELLED")
    claim(db, others[0], p1, 2, 65000, "PENDING")
    claim(db, others[1], p2, 12, 54000, "APPROVED", approved=54000, remarks="Surveyor report verified.",
          description="Front-end collision; garage estimate attached.")
    claim(db, others[2], p3, 35, 120000, "SETTLED", approved=120000, remarks="Diagnosis confirmed.",
          description="Diagnosed with a listed critical illness; reports attached.")
    claim(db, others[3], p4, 28, 150000, "REJECTED", remarks="Damage caused by lack of maintenance is excluded.",
          description="Water seepage damaged the living room walls.")
    claim(db, others[1], p2, 1, 12000, "PENDING", description="Windshield cracked by a falling branch.")

    # --- A failed payment attempt, notifications, support tickets, activity log ---
    pending = db.scalar(select(Purchase).where(Purchase.user_id == demo.id, Purchase.status == "PENDING_PAYMENT"))
    db.add(Payment(purchase_id=pending.id, user_id=demo.id, policy_name=pending.policy_name,
                   policy_number=pending.policy_number, amount=pending.premium, method="CARD",
                   method_detail="Card •••• 0002", status="FAILED",
                   failure_reason="Card declined by the bank (simulated test card)",
                   transaction_id=f"TXN-{uuid.uuid4().hex[:12].upper()}", created_at=days_ago(1, hour=18)))
    db.add_all([
        Notification(user_id=demo.id, title="Policy activated", is_read=True, created_at=days_ago(40),
                     message=f"{car.policy_name} ({car.policy_number}) is now active."),
        Notification(user_id=demo.id, title="Claim under review", created_at=days_ago(4),
                     message="An officer is now reviewing your car claim."),
        Notification(user_id=demo.id, title="Renewal due", created_at=days_ago(0),
                     message=f"{health.policy_name} expires on {health.end_date}. Renew now to stay protected."),
        Notification(user_id=admin.id, title="New claim to review", created_at=days_ago(2),
                     message=f"Claim from {others[0].full_name} for ₹65,000."),
    ])
    db.add_all([
        SupportTicket(user_id=demo.id, user_name=demo.full_name, category="Claim", status="ANSWERED",
                      subject="Documents needed for car claim",
                      message="Which documents should I upload for my car damage claim?",
                      admin_reply="Please upload the repair estimate, photos of the damage and your driving licence.",
                      created_at=days_ago(4)),
        SupportTicket(user_id=others[2].id, user_name=others[2].full_name, category="Policy", status="OPEN",
                      subject="Can I add my parents to my plan?",
                      message="I would like to add my parents to my health insurance. Is that possible?",
                      created_at=days_ago(1)),
    ])
    db.add_all([
        ActivityLog(actor_id=admin.id, actor_name=admin.full_name, actor_role="admin", action="CLAIM_SETTLED",
                    entity="claim", entity_id=1, details="₹38,500", created_at=days_ago(140)),
        ActivityLog(actor_id=admin.id, actor_name=admin.full_name, actor_role="admin", action="CLAIM_REJECTED",
                    entity="claim", entity_id=6, details="Damage caused by lack of maintenance is excluded.",
                    created_at=days_ago(25)),
        ActivityLog(actor_id=demo.id, actor_name=demo.full_name, actor_role="client", action="CLAIM_SUBMITTED",
                    entity="claim", entity_id=2, details=car.policy_name, created_at=days_ago(5)),
    ])
    # Policy Help demo: a second health policy (for the parents) bought 2 weeks ago, so it is still inside
    # its waiting periods. Added last so the "random" history above stays exactly the same.
    buy(db, demo, by_name["Family Health Shield"], days_back=14, age=58, members=2, method=("UPI", "UPI demo@okbank"))
    db.commit()


def seed_waiting_rules(db) -> None:
    """Demo waiting periods for every Health plan; other plans have none."""
    health_plans = db.scalars(select(Policy).where(Policy.category == "Health")).all()
    db.add_all(WaitingRule(plan_id=plan.id, rule_name=name, days=days, accident_exempt=exempt)
               for plan in health_plans for name, days, exempt in HEALTH_WAITING_RULES)
    db.commit()


def main() -> None:
    if "--reset" in sys.argv:
        print("Resetting database (all data will be deleted)...")
        assistant_service.drop_storage()  # knowledge documents/chunks/waiting rules (files are under uploads/)
        Base.metadata.drop_all(bind=engine)
        shutil.rmtree(settings.UPLOAD_DIR, ignore_errors=True)
    Base.metadata.create_all(bind=engine)
    assistant_ready = assistant_service.init_storage()
    with SessionLocal() as db:
        if db.scalar(select(User).limit(1)):
            print("Database already has data — nothing added. Use --reset to start fresh.")
            return
        seed(db)
        if assistant_ready:
            seed_waiting_rules(db)
        else:
            print("WARNING: assistant storage (pgvector) not available - waiting rules not seeded.")
    print("Seed complete.\n  Admin : admin@insurance.com / admin123\n  Client: client@demo.com / client123")


if __name__ == "__main__":
    main()
