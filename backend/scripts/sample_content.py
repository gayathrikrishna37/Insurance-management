"""Text of the demo knowledge base (used by make_sample_docs.py). Demo wording only - not a real insurer's.

- COMMON_SITUATIONS: everyday examples added to each plan's policy wording (must agree with the waiting rules
  in seed.py: general 30 days except accidents; joint replacement / cataract / hernia 2 years; pre-existing 3 years).
- GUIDES: general documents. Each has a file name (.docx or .pdf decides the format), title, doc_type, the plan it
  belongs to (None = all plans) and sections: (heading, [paragraphs]). A paragraph starting with "- " is a bullet.
No premiums or prices are mentioned anywhere (benefit limits are fine).
"""

COMMON_SITUATIONS = {
    "Family Health Shield": [
        "Hospitalised for 3 days with dengue, malaria, typhoid or pneumonia: covered once the 30-day general waiting "
        "period is over, as an in-patient hospitalisation.",
        "Fever, cold or cough treated at home, with a doctor visit or with pharmacy medicines only: not covered, because "
        "outpatient treatment is excluded. The same fever is covered if you are admitted to hospital for 24 hours or more.",
        "Fractured arm or leg in a road accident or a fall at home: covered from the first day of the policy, because "
        "accidents have no waiting period.",
        "Knee or hip replacement: covered only after the 2-year joint replacement waiting period, unless the joint is "
        "damaged in an accident.",
        "Cataract surgery: covered as a day-care procedure after the 2-year cataract waiting period.",
        "Hernia operation: covered after the 2-year hernia waiting period.",
        "Diabetes, high blood pressure, thyroid or asthma you had before buying the policy: treatment and complications "
        "are covered only after the 3-year pre-existing disease waiting period.",
        "Pregnancy, delivery of a baby or IVF: not covered under this plan.",
        "Cosmetic surgery, hair transplant, braces or teeth whitening: not covered.",
        "Mental illness that needs hospital admission, such as severe depression: covered like any other illness.",
        "Your mother or father is admitted to hospital: covered only if the parent is listed as an insured member on "
        "the policy schedule.",
        "Ambulance to reach the hospital in an emergency: covered up to Rs. 3,000 per hospitalisation.",
    ],
    "Senior Citizen Care": [
        "Hospitalised with pneumonia, dengue or heart failure: covered after the 30-day general waiting period, and "
        "you pay 20% of the approved claim yourself (co-payment).",
        "Fall at home that breaks the hip: covered from day one because it is an accident, including hip replacement "
        "needed because of the fall (20% co-payment applies).",
        "Planned knee replacement for arthritis: covered only after the 2-year joint replacement waiting period.",
        "Cataract operation: covered after the 2-year cataract waiting period.",
        "Diabetes or blood pressure you already had: covered only after the 3-year pre-existing disease waiting period.",
        "Treatment at home for more than 3 days because no hospital bed was available: covered as domiciliary treatment "
        "when a doctor confirms it in writing.",
        "Ayurveda treatment as an in-patient in a government-recognised hospital: covered as AYUSH treatment.",
        "Hearing aids, spectacles, contact lenses or a routine doctor visit: not covered.",
    ],
    "Critical Illness Care": [
        "First heart attack diagnosed more than 90 days after the policy started: the full sum insured is paid as a "
        "lump sum, if the person survives 30 days after diagnosis.",
        "Cancer diagnosed within the first 90 days of the policy: not covered.",
        "Hospitalised for dengue, typhoid or a fracture: not covered, because these are not listed critical illnesses "
        "and this plan does not pay hospital bills.",
        "Diabetes or high blood pressure: not covered, because they are not listed critical illnesses.",
        "Kidney failure needing regular dialysis: covered as a listed critical illness after the first 90 days.",
        "Angioplasty or other minor heart procedures: not a listed critical illness, so not covered.",
    ],
    "Term Life Secure": [
        "The life assured dies from an illness such as cancer or a heart attack during the policy term: the sum insured "
        "is paid to the nominee.",
        "The life assured dies in a road accident: the sum insured is paid to the nominee.",
        "Hospital bills, surgery or medicines while the life assured is alive: not covered - this is a life plan, not "
        "a health plan.",
        "Doctors certify a terminal illness with less than 12 months to live: the benefit is paid early.",
        "Death by suicide in the first 12 months: only 80% of premiums paid are refunded.",
        "Death while skydiving or motor racing: not covered (hazardous sports).",
        "The life assured is alive at the end of the term: nothing is paid (no maturity benefit).",
    ],
    "Comprehensive Car Cover": [
        "Car damaged in a collision or after hitting a pole: covered (own damage), with depreciation on plastic and "
        "rubber parts.",
        "Car stolen from outside your home: covered up to the insured declared value if it is not found; file a police "
        "FIR within 24 hours.",
        "Car damaged in a flood, cyclone or by a falling tree: covered as a natural calamity.",
        "Engine damaged because the car was driven into deep water: not covered (consequential damage).",
        "Tyre burst or worn brakes without an accident: not covered (wear and tear).",
        "Your car hits a pedestrian or another vehicle: the third party's injury or damage is covered.",
        "Friend drives your car with a valid licence and your permission: covered.",
        "Driver was drunk or had no valid licence: not covered.",
        "Only the music system or wheels are stolen: not covered.",
        "Car used as a taxi or for deliveries: not covered.",
    ],
    "Two-Wheeler Protect": [
        "Bike or scooter stolen from a parking lot: covered up to the insured declared value if not recovered within "
        "60 days; file a police FIR within 24 hours.",
        "Skidded on a wet road and damaged the bike: covered (accident damage).",
        "Owner-rider permanently disabled in an accident: personal accident cover pays; pillion riders are not covered.",
        "Engine seized after riding through flood water: not covered (consequential loss).",
        "Damage from a flood or storm while parked: natural calamities are not listed in this plan, so ask support "
        "before claiming.",
        "Helmet or accessories stolen without the bike: not covered.",
        "Racing, stunt riding or drunk riding: not covered.",
    ],
    "Home Protect Plus": [
        "Fire caused by a short circuit: damage to the building and contents is covered.",
        "Burglary with a broken lock or window: stolen TV, laptop or jewellery is covered; report to the police within "
        "24 hours.",
        "Flood water enters the house or the roof is damaged in a cyclone: covered.",
        "Cracks in walls after an earthquake: covered.",
        "Water seepage, dampness or cracks from poor maintenance: not covered.",
        "Theft by a house maid or family member, or jewellery that is simply missing: not covered.",
        "House locked and empty for 3 months, then burgled: not covered (unoccupied for more than 60 days).",
    ],
    "Global Travel Guard": [
        "Food poisoning or dengue while abroad needing hospital treatment: covered as emergency medical treatment.",
        "Flight delayed by more than 12 hours: meals and hotel stay are covered.",
        "Checked-in baggage permanently lost by the airline: covered; get the airline's Property Irregularity Report.",
        "Passport lost abroad: the cost of a duplicate passport or emergency certificate is covered.",
        "Injury while scuba diving or skiing: not covered (adventure sports).",
        "Treatment of a heart condition you already had: not covered, except life-threatening emergencies up to a "
        "limited amount.",
        "Trip cancelled because of work: not covered; cancellation is covered only for death or serious illness of you or "
        "a close family member, or a natural disaster at the destination.",
        "A holiday within India: not covered - the plan covers international trips only.",
    ],
}

_CLAIM_DOCS = {
    "Health": "Discharge summary, final hospital bill with breakup, payment receipts, investigation reports, doctor's "
              "prescriptions, and a cancelled cheque for reimbursement.",
    "Life": "Claim form, death certificate, the nominee's ID proof and bank details, policy number; for illness the "
            "medical records; for accidents the police FIR and post-mortem report.",
    "Motor": "Claim form, driving licence, registration certificate, photos of the damage and the repair estimate; for "
             "theft or third-party injury, the police FIR; for theft, both keys.",
    "Home": "Photos of the damage, purchase bills of damaged or stolen items, the police FIR for burglary, and a repair "
            "estimate. Keep damaged items for inspection.",
    "Travel": "Hospital bills and medical reports, boarding passes and tickets, the airline's Property Irregularity Report "
              "for baggage, and a police report for theft or loss of passport.",
}

GUIDES = [
    # ---------------- DOCX (Word) documents ----------------
    {
        "file": "claim_guidelines.docx", "title": "Claim Guidelines", "doc_type": "claim_guidelines", "plan": None,
        "sections": [
            ("How to file a claim", [
                "Log in, open Claims, choose New claim, select the active policy, enter the claim amount, the incident "
                "date and what happened, and attach bills, reports or photos (PDF, JPG or PNG, up to 5 files).",
                "You can also ask Policy Help first; if it says your situation is likely covered, the File claim button "
                "opens the claim form already filled in."]),
            ("Time limits", [
                "Tell us as soon as possible: within 24 hours for emergencies, accidents and theft, and 48 hours before a "
                "planned hospital admission. Submit all documents within 30 days of discharge or of the incident."]),
            ("Documents needed", [f"- {cat} claims: {text}" for cat, text in _CLAIM_DOCS.items()]),
            ("What happens after you submit", [
                "Pending: we have received the claim. Under review: a claims officer checks the documents against the "
                "policy wording. Approved (fully or partially) or Rejected, always with a reason. Settled: the money has "
                "been paid to you or to the hospital or garage.",
                "Most claims are decided within 15 days of receiving all documents."]),
            ("Common reasons for rejection", [
                "- The event is listed in the exclusions.",
                "- The claim falls inside a waiting period.",
                "- The policy had expired or was cancelled when the event happened.",
                "- The affected person is not insured under the policy.",
                "- Documents are missing, or the claim was reported late without a valid reason.",
                "- Information given when buying the policy was wrong or hidden."]),
        ],
    },
    {
        "file": "faq.docx", "title": "Frequently Asked Questions", "doc_type": "faq", "plan": None,
        "sections": [
            ("Is dengue or malaria covered?", [
                "Yes under our health plans (Family Health Shield and Senior Citizen Care) when you are hospitalised for "
                "at least 24 hours and the 30-day general waiting period is over. Critical Illness Care does not cover "
                "dengue because it is not a listed critical illness."]),
            ("Is fever covered?", [
                "A fever treated at home or with a doctor visit is outpatient treatment and is not covered. If the fever "
                "needs admission to hospital for 24 hours or more (for example dengue, typhoid or a severe infection), "
                "the hospitalisation is covered under the health plans after the general waiting period."]),
            ("What is a waiting period?", [
                "A period after the policy starts during which certain treatments are not covered. All illnesses have a "
                "30-day general waiting period; some treatments such as knee replacement or cataract have 2 years; "
                "pre-existing diseases have 3 years. Accidents are covered from day one."]),
            ("Are accidents covered from the first day?", [
                "Yes. Injuries from accidents such as road accidents, falls and burns are covered from the policy start "
                "date under the health plans, without the general waiting period."]),
            ("What is cashless treatment?", [
                "At a network hospital we pay the hospital directly after approving a pre-authorisation request; you only "
                "pay for items that are not covered. See the Cashless and Reimbursement Guide."]),
            ("Is a doctor visit without admission covered?", [
                "No. Outpatient consultations and pharmacy bills without hospitalisation are not covered, except the "
                "pre- and post-hospitalisation expenses linked to a covered hospital stay."]),
            ("Are my parents covered?", [
                "Only if they are listed as insured members on the policy schedule. People aged 60 or above can also buy "
                "Senior Citizen Care."]),
            ("Is maternity or delivery covered?", ["No. Pregnancy, delivery and infertility treatment are not covered by "
                                                   "our current plans."]),
            ("Is cosmetic surgery covered?", ["No. Cosmetic and aesthetic treatment is excluded under all plans, unless it "
                                              "is reconstruction needed after an accident."]),
            ("Can I claim on two policies for the same bill?", [
                "You can split one hospital bill between two health policies, but the total paid can never be more than "
                "the actual bill."]),
            ("My claim was rejected. What can I do?", [
                "Read the reason in the claim details, then raise a ticket in Help & Support with any missing documents. "
                "You can also ask for a review by the grievance officer or approach the Insurance Ombudsman."]),
            ("Does the Policy Help assistant decide my claim?", [
                "No. It gives guidance based on the policy documents. The final decision is made during claim review."]),
        ],
    },
    {
        "file": "terms_and_conditions.docx", "title": "Terms and Conditions", "doc_type": "terms", "plan": None,
        "sections": [
            ("Definitions", [
                "Hospitalisation: admission to a hospital for at least 24 consecutive hours, except day-care procedures.",
                "Accident: a sudden, unforeseen and involuntary event caused by external, visible and violent means, such "
                "as a road accident, a fall or a burn. An illness is not an accident.",
                "Pre-existing disease: any condition, illness or injury diagnosed, treated or showing symptoms within 48 "
                "months before the policy start date.",
                "Insured person: a person named in the policy schedule."]),
            ("Policy period and renewal", [
                "The policy runs from the start date to the end date in the schedule. Renewal opens 30 days before expiry; "
                "a renewed policy starts the day after the old one ends, so there is no gap in cover.",
                "An expired policy does not cover any event that happens after its end date."]),
            ("Free look and cancellation", [
                "You may cancel within 15 days of receiving the policy if you disagree with its terms. A refunded policy "
                "is cancelled and covers nothing."]),
            ("Disclosure and fraud", [
                "You must answer all questions truthfully. Wrong or hidden information, or a fraudulent claim, can lead "
                "to the claim being rejected and the policy being cancelled."]),
            ("Grievances", [
                "Raise a ticket in Help & Support. If it is not resolved within 15 days you can write to the grievance "
                "officer or approach the Insurance Ombudsman."]),
        ],
    },
    {
        "file": "underwriting_guidelines.docx", "title": "Underwriting Guidelines", "doc_type": "underwriting",
        "plan": None,
        "sections": [
            ("Who can buy", [
                "Each plan has entry ages shown on the plan page: for example Family Health Shield 18-65, Senior Citizen "
                "Care 60-80, Term Life Secure 18-60 and Global Travel Guard 1-75."]),
            ("Medical tests", [
                "Senior Citizen Care needs no medical test up to age 70. Above that, or when the proposal form shows a "
                "serious condition, we may ask for a health check-up before accepting the proposal."]),
            ("Declaring your health", [
                "Declare every existing illness, medicine and past operation in the proposal form. Declared pre-existing "
                "diseases are covered after their waiting period; hidden ones can lead to claims being rejected."]),
            ("Adding family members", [
                "Family members can be added to a health plan at renewal. Each new member starts their own waiting "
                "periods from the date they are added."]),
            ("Changing plans (portability)", [
                "When you move from another insurer's health plan without a break, the waiting periods you have already "
                "completed there are credited, up to the cover you had before."]),
        ],
    },
    {
        "file": "policy_servicing_guide.docx", "title": "Policy Servicing Guide", "doc_type": "terms", "plan": None,
        "sections": [
            ("Renewing your policy", [
                "Renewal opens 30 days before the end date: open My Policies and choose Renew. Renew on time to keep your "
                "waiting-period credit; a policy renewed after it has lapsed starts its waiting periods again."]),
            ("Changing the nominee", ["Raise a Help & Support ticket with the new nominee's name and relationship."]),
            ("Downloading documents", [
                "Your policy certificate is available on My Policies and payment receipts on Payments, as PDF files."]),
            ("Cancelling a policy", [
                "Within the 15-day free-look period the premium is refunded. A cancelled or refunded policy covers nothing "
                "from the date of cancellation."]),
        ],
    },
    {
        "file": "family_health_shield_benefit_schedule.docx", "title": "Family Health Shield - Benefit Schedule",
        "doc_type": "policy_wording", "plan": "Family Health Shield",
        "sections": [
            ("Room rent and ICU limits", [
                "- Room rent: up to 1% of the sum insured per day.",
                "- ICU: up to 2% of the sum insured per day.",
                "If you choose a more expensive room, other charges of that stay (except medicines) are reduced in the "
                "same proportion."]),
            ("Other limits", [
                "- Ambulance: up to Rs. 3,000 per hospitalisation.",
                "- Annual health check-up: once every policy year for each adult insured person.",
                "- Pre-hospitalisation: 60 days. Post-hospitalisation: 90 days."]),
            ("No-claim bonus", [
                "For every claim-free year the sum insured increases by 10%, up to 50%, at no extra cost."]),
        ],
    },
    # ---------------- PDF documents ----------------
    {
        "file": "glossary_of_insurance_terms.pdf", "title": "Glossary of Insurance Terms", "doc_type": "terms",
        "plan": None,
        "sections": [
            ("Sum insured", ["The maximum amount the policy pays in one policy year (health) or in total (life)."]),
            ("Waiting period", ["Time after the policy start during which some treatments are not covered. Accidents "
                                "usually have no waiting period."]),
            ("Co-payment", ["The share of every approved claim you pay yourself, for example 20% under Senior Citizen "
                            "Care."]),
            ("Day-care procedure", ["A treatment that needs less than 24 hours in hospital because of modern technology, "
                                    "such as cataract surgery or chemotherapy."]),
            ("Cashless claim", ["The insurer pays the network hospital or garage directly."]),
            ("Reimbursement claim", ["You pay first and claim the money back with bills and reports."]),
            ("Insured declared value (IDV)", ["The current market value of a vehicle; the most a motor policy pays for "
                                              "theft or total loss."]),
            ("No-claim bonus", ["A reward for a claim-free year: extra sum insured on health plans, a discount on motor "
                                "plans."]),
            ("Nominee", ["The person who receives the money if the insured person dies."]),
            ("Free-look period", ["15 days after receiving the policy to cancel it with a refund."]),
            ("Exclusion", ["Something the policy does not pay for, listed in the policy wording."]),
        ],
    },
    {
        "file": "cashless_and_reimbursement_guide.pdf", "title": "Cashless and Reimbursement Guide",
        "doc_type": "claim_guidelines", "plan": None,
        "sections": [
            ("Cashless treatment at a network hospital", [
                "- Show your policy certificate and photo ID at the hospital insurance desk.",
                "- The hospital sends a pre-authorisation request to us.",
                "- We reply within 2 hours for emergencies and 24 hours for planned admissions.",
                "- At discharge we settle the covered bill directly; you pay only non-covered items."]),
            ("Reimbursement at any other hospital", [
                "Pay the hospital, then file a claim within 30 days of discharge with the discharge summary, final bill, "
                "payment receipts, reports and prescriptions."]),
            ("Items that are never paid", [
                "Toiletries, gloves, diapers, attendant charges, registration fees and food for visitors are not payable "
                "under any health plan."]),
            ("Emergency admission", [
                "In an emergency go to the nearest hospital first; tell us within 24 hours of admission."]),
        ],
    },
    {
        "file": "day_care_procedures_list.pdf", "title": "Day-care Procedures List", "doc_type": "policy_wording",
        "plan": None,
        "sections": [
            ("What a day-care procedure is", [
                "A treatment that needs less than 24 hours in hospital. Under Family Health Shield and Senior Citizen Care "
                "it is covered as if it were a hospitalisation, subject to waiting periods."]),
            ("Covered day-care procedures", [
                "- Cataract surgery (after its 2-year waiting period).",
                "- Chemotherapy and radiotherapy for cancer.",
                "- Dialysis for kidney failure.",
                "- Removal of kidney stones by lithotripsy.",
                "- Tonsil removal (tonsillectomy).",
                "- Reduction of a fracture or dislocation under anaesthesia.",
                "- Removal of a gall bladder by keyhole surgery.",
                "- Coronary angiography."]),
            ("Not day-care procedures", [
                "Dental treatment, routine diagnostic tests and outpatient consultations are not day-care procedures."]),
        ],
    },
    {
        "file": "critical_illness_list.pdf", "title": "Critical Illness Care - List of Covered Illnesses",
        "doc_type": "policy_wording", "plan": "Critical Illness Care",
        "sections": [
            ("How the benefit works", [
                "The full sum insured is paid once, on the first diagnosis of a listed illness, if the diagnosis is made "
                "more than 90 days after the policy start and the person survives 30 days after the diagnosis."]),
            ("Listed critical illnesses (selection)", [
                "- Cancer of specified severity.",
                "- First heart attack of specified severity.",
                "- Open chest bypass surgery (CABG).",
                "- Stroke resulting in permanent symptoms.",
                "- Kidney failure requiring regular dialysis.",
                "- Major organ or bone marrow transplant.",
                "- Permanent paralysis of limbs.",
                "- Multiple sclerosis with persisting symptoms.",
                "- Blindness and deafness.",
                "- Coma of specified severity."]),
            ("Not critical illnesses", [
                "Dengue, typhoid, malaria, fractures, diabetes, high blood pressure and angioplasty are not listed "
                "critical illnesses and are not paid under this plan."]),
        ],
    },
    {
        "file": "motor_claims_handbook.pdf", "title": "Motor Claims Handbook", "doc_type": "claim_guidelines",
        "plan": None,
        "sections": [
            ("After an accident", [
                "- Make sure everyone is safe and call emergency services if anyone is hurt.",
                "- Take photos of the vehicles, the road and the number plates.",
                "- Inform us before moving the vehicle to a garage; do not start repairs before inspection.",
                "- If a third party is injured or property is damaged, file a police FIR."]),
            ("If your vehicle is stolen", [
                "File a police FIR within 24 hours, inform us immediately, and keep both keys and the registration "
                "certificate. Cars are settled if not traced after the police final report; two-wheelers after 60 days."]),
            ("Depreciation on parts", [
                "- Rubber, nylon and plastic parts, tyres and batteries: 50%.",
                "- Fibreglass parts: 30%.",
                "- Metal parts: by vehicle age, from 0% (under 6 months) up to 50% (over 10 years)."]),
            ("No-claim bonus", [
                "Each claim-free year earns a no-claim discount on the next renewal, from 20% up to 50%. Making a claim "
                "resets it."]),
            ("Cashless garages", [
                "At a network garage we pay the garage directly after the surveyor approves the estimate; you pay only "
                "the depreciation and non-covered parts."]),
        ],
    },
    {
        "file": "travel_emergency_guide.pdf", "title": "Travel Emergency Guide", "doc_type": "claim_guidelines",
        "plan": "Global Travel Guard",
        "sections": [
            ("Medical emergency abroad", [
                "Call the 24x7 assistance line before treatment where possible so we can arrange cashless treatment at a "
                "partner hospital. Keep all bills and reports."]),
            ("Flight delay", [
                "For a delay of more than 12 hours, keep the airline's delay certificate and the receipts for meals and "
                "hotel stay."]),
            ("Lost or delayed baggage", [
                "Report it at the airline counter before leaving the airport and get the Property Irregularity Report. "
                "Baggage delayed by more than 12 hours pays for essentials such as clothes and toiletries."]),
            ("Lost passport", [
                "Report the loss to the local police and contact the Indian embassy or consulate for an emergency "
                "certificate. Keep the receipts."]),
        ],
    },
    {
        "file": "home_and_life_claims_guide.pdf", "title": "Home and Life Claims Guide", "doc_type": "claim_guidelines",
        "plan": None,
        "sections": [
            ("Home: fire, flood or storm damage", [
                "Make the home safe, take photos, inform us within 7 days, and keep damaged items for the surveyor. Do "
                "not throw away anything before inspection."]),
            ("Home: burglary", [
                "Inform the police within 24 hours and us immediately. The claim needs signs of forced entry and the FIR. "
                "Valuables are covered when kept in a locked cupboard or safe."]),
            ("Life: how a nominee claims", [
                "The nominee submits the claim form, death certificate, ID proof and bank details. Claims in the first "
                "3 years may be investigated to check the details given when the policy was bought."]),
            ("Life: terminal illness", [
                "Submit the certificate from two specialist doctors confirming a life expectancy of less than 12 months."]),
        ],
    },
]
