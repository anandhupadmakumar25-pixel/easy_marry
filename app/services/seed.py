from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.db_models import (
    AdminQuery,
    CoinPackage,
    CoinTransaction,
    ConnectionRequest,
    ContactUnlock,
    Notification,
    Shortlist,
    User,
    UserProfile,
)

DEMO_PROFILES = [
    {
        "first_name": "Ananya",
        "last_name": "Nair",
        "mobile": "9876543211",
        "email": "ananya.nair@easymarry.in",
        "aadhar_verified": True,
        "agent_verified": True,
        "is_subscription_active": True,
        "coin_balance": 240,
        "gender": "Female",
        "dob": "1997-05-14",
        "marital_status": "Never Married",
        "city": "Kochi",
        "state": "Kerala",
        "country": "India",
        "religion": "Hindu",
        "caste": "Nair",
        "qualification": "M.Tech Computer Science",
        "occupation": "Senior Software Engineer",
        "income": 1800000,
        "height_mm": 1650,
        "weight_g": 56000,
        "star": "Rohini",
        "dosham": "No Dosham",
        "bio": "Warm, family-oriented software architect who loves classical music, travel, and weekend treks.",
        "photos": [
            "https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?auto=format&fit=crop&w=800&q=80",
            "https://images.unsplash.com/photo-1594744803329-e58b31de215f?auto=format&fit=crop&w=800&q=80",
        ],
    },
    {
        "first_name": "Arjun",
        "last_name": "Menon",
        "mobile": "9876543212",
        "email": "arjun.menon@easymarry.in",
        "aadhar_verified": True,
        "agent_verified": True,
        "is_subscription_active": True,
        "coin_balance": 200,
        "gender": "Male",
        "dob": "1994-11-02",
        "marital_status": "Never Married",
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India",
        "religion": "Hindu",
        "caste": "Menon",
        "qualification": "MBA Finance (IIM)",
        "occupation": "Product Manager",
        "income": 2800000,
        "height_mm": 1780,
        "weight_g": 74000,
        "star": "Ashwini",
        "dosham": "No Dosham",
        "bio": "Passionate about fintech, marathon running, and meaningful conversations. Looking for a supportive partner.",
        "photos": [
            "https://images.unsplash.com/photo-1506794778202-cad84cf45f1d?auto=format&fit=crop&w=800&q=80",
            "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=800&q=80",
        ],
    },
    {
        "first_name": "Meera",
        "last_name": "Thomas",
        "mobile": "9876543213",
        "email": "meera.thomas@easymarry.in",
        "aadhar_verified": True,
        "agent_verified": False,
        "is_subscription_active": False,
        "coin_balance": 80,
        "gender": "Female",
        "dob": "1996-08-21",
        "marital_status": "Never Married",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "country": "India",
        "religion": "Christian",
        "caste": "Syrian Catholic",
        "qualification": "MBBS, MD",
        "occupation": "Resident Pediatrician",
        "income": 1500000,
        "height_mm": 1620,
        "weight_g": 54000,
        "star": "N/A",
        "dosham": "No",
        "bio": "Doctor by profession, baker at heart. Value kindness, honesty, and strong family bonds.",
        "photos": [
            "https://images.unsplash.com/photo-1544005313-94ddf0286df2?auto=format&fit=crop&w=800&q=80",
            "https://images.unsplash.com/photo-1580489944761-15a19d654956?auto=format&fit=crop&w=800&q=80",
        ],
    },
    {
        "first_name": "Rohan",
        "last_name": "Sharma",
        "mobile": "9876543214",
        "email": "rohan.sharma@easymarry.in",
        "aadhar_verified": True,
        "agent_verified": True,
        "is_subscription_active": True,
        "coin_balance": 150,
        "gender": "Male",
        "dob": "1993-03-19",
        "marital_status": "Never Married",
        "city": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "religion": "Hindu",
        "caste": "Brahmin",
        "qualification": "B.Tech IIT Bombay",
        "occupation": "VP Engineering",
        "income": 3600000,
        "height_mm": 1810,
        "weight_g": 78000,
        "star": "Mrigashira",
        "dosham": "No Dosham",
        "bio": "Tech leader, classical guitar enthusiast, and foodie. Seeking an ambitious yet grounded life partner.",
        "photos": [
            "https://images.unsplash.com/photo-1500648767791-00dcc994a43e?auto=format&fit=crop&w=800&q=80",
        ],
    },
    {
        "first_name": "Zoya",
        "last_name": "Khan",
        "mobile": "9876543215",
        "email": "zoya.khan@easymarry.in",
        "aadhar_verified": True,
        "agent_verified": True,
        "is_subscription_active": True,
        "coin_balance": 100,
        "gender": "Female",
        "dob": "1998-01-10",
        "marital_status": "Never Married",
        "city": "Hyderabad",
        "state": "Telangana",
        "country": "India",
        "religion": "Muslim",
        "caste": "Sunni",
        "qualification": "M.Des NID",
        "occupation": "Lead UX Designer",
        "income": 1600000,
        "height_mm": 1640,
        "weight_g": 55000,
        "star": "N/A",
        "dosham": "No",
        "bio": "Design thinker, art gallery regular, and coffee connoisseur. Looking for mutual respect and shared dreams.",
        "photos": [
            "https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=800&q=80",
        ],
    },
    {
        "first_name": "Vikram",
        "last_name": "Reddy",
        "mobile": "9876543216",
        "email": "vikram.reddy@easymarry.in",
        "aadhar_verified": False,
        "agent_verified": True,
        "is_subscription_active": False,
        "coin_balance": 60,
        "gender": "Male",
        "dob": "1995-07-28",
        "marital_status": "Never Married",
        "city": "Hyderabad",
        "state": "Telangana",
        "country": "India",
        "religion": "Hindu",
        "caste": "Reddy",
        "qualification": "MS Data Science",
        "occupation": "AI Research Scientist",
        "income": 2400000,
        "height_mm": 1760,
        "weight_g": 72000,
        "star": "Swati",
        "dosham": "No Dosham",
        "bio": "Building AI systems by day, stargazing and reading sci-fi by night.",
        "photos": [
            "https://images.unsplash.com/photo-1519085360753-af0119f7cbe7?auto=format&fit=crop&w=800&q=80",
        ],
    },
    {
        "first_name": "Chetana",
        "last_name": "Subramanian Nair",
        "mobile": "9876543217",
        "email": "chetana.nair@easymarry.in",
        "aadhar_verified": True,
        "agent_verified": True,
        "is_subscription_active": True,
        "coin_balance": 180,
        "gender": "Female",
        "dob": "1997-06-12",
        "marital_status": "Never Married",
        "city": "Pune",
        "state": "Maharashtra",
        "country": "India",
        "religion": "Hindu",
        "caste": "Nair",
        "qualification": "MSc Computer Science",
        "occupation": "Senior Software Engineer",
        "income": 1400000,
        "height_mm": 1610,
        "weight_g": 62000,
        "star": "Rohini",
        "dosham": "No",
        "bio": "Strong coffee, bold ideas, and a touch of mischief. I blend elegance with humour to make tech smart and stylish.",
        "photos": [
            "https://images.unsplash.com/photo-1614283233556-f35b0c801ef1?auto=format&fit=crop&w=800&q=80",
            "https://images.unsplash.com/photo-1607746882042-944635dfe10e?auto=format&fit=crop&w=800&q=80",
        ],
    },
    {
        "first_name": "Siddharth",
        "last_name": "Iyer",
        "mobile": "9876543218",
        "email": "siddharth.iyer@easymarry.in",
        "aadhar_verified": True,
        "agent_verified": True,
        "is_subscription_active": True,
        "coin_balance": 220,
        "gender": "Male",
        "dob": "1993-09-15",
        "marital_status": "Never Married",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "country": "India",
        "religion": "Hindu",
        "caste": "Iyer",
        "qualification": "Chartered Accountant",
        "occupation": "Investment Banker",
        "income": 3200000,
        "height_mm": 1790,
        "weight_g": 75000,
        "star": "Hasta",
        "dosham": "No Dosham",
        "bio": "Carnatic music lover, avid reader, and finance professional looking for a warm, educated partner.",
        "photos": [
            "https://images.unsplash.com/photo-1539571696357-5a69c17a67c6?auto=format&fit=crop&w=800&q=80",
        ],
    },
    {
        "first_name": "Aleena",
        "last_name": "Francis",
        "mobile": "9876543219",
        "email": "aleena.francis@easymarry.in",
        "aadhar_verified": True,
        "agent_verified": True,
        "is_subscription_active": False,
        "coin_balance": 90,
        "gender": "Female",
        "dob": "1996-12-03",
        "marital_status": "Never Married",
        "city": "Thrissur",
        "state": "Kerala",
        "country": "India",
        "religion": "Christian",
        "caste": "Roman Catholic",
        "qualification": "B.Arch",
        "occupation": "Principal Architect",
        "income": 1300000,
        "height_mm": 1630,
        "weight_g": 55000,
        "star": "N/A",
        "dosham": "No",
        "bio": "Sustainable architecture enthusiast, nature photographer, and passionate traveler.",
        "photos": [
            "https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=800&q=80",
        ],
    },
    {
        "first_name": "Kabir",
        "last_name": "Gill",
        "mobile": "9876543220",
        "email": "kabir.gill@easymarry.in",
        "aadhar_verified": True,
        "agent_verified": False,
        "is_subscription_active": True,
        "coin_balance": 140,
        "gender": "Male",
        "dob": "1994-04-22",
        "marital_status": "Never Married",
        "city": "New Delhi",
        "state": "Delhi",
        "country": "India",
        "religion": "Sikh",
        "caste": "Jat",
        "qualification": "MS Mechanical Engineering",
        "occupation": "EV Operations Lead",
        "income": 2600000,
        "height_mm": 1830,
        "weight_g": 80000,
        "star": "N/A",
        "dosham": "No",
        "bio": "Clean-energy builder, weekend cyclist, and family-oriented person.",
        "photos": [
            "https://images.unsplash.com/photo-1492562080023-ab3db95bfbce?auto=format&fit=crop&w=800&q=80",
        ],
    },
]


def seed_database(db: Session):
    # 1. Coin Packages
    if db.query(CoinPackage).count() == 0:
        packages = [
            CoinPackage(
                name="Starter Spark",
                coins=20,
                bonus_coins=5,
                price_inr=99,
                badge="Best Value",
                description="Unlock up to 2 verified contact details",
            ),
            CoinPackage(
                name="Gold Match",
                coins=50,
                bonus_coins=15,
                price_inr=499,
                badge="Most Popular",
                description="Priority visibility + 6 contact unlocks",
            ),
            CoinPackage(
                name="Platinum Forever",
                coins=150,
                bonus_coins=50,
                price_inr=1299,
                badge="Premium",
                description="Unlimited interest requests + dedicated advisor",
            ),
        ]
        db.add_all(packages)
        db.commit()

    # 2. Admin Account
    admin = db.query(User).filter(User.mobile == "9999999999").first()
    if not admin:
        admin = User(
            first_name="EasyMarry",
            last_name="Admin",
            mobile="9999999999",
            mobile_verified=True,
            email="admin@easymarry.in",
            email_verified=True,
            aadhar_verified=True,
            agent_verified=True,
            is_active=True,
            is_subscription_active=True,
            password_hash=hash_password("Admin@123"),
            role="admin",
            coin_balance=9999,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        db.add(UserProfile(user_id=admin.id, gender="Other", city="Kochi", state="Kerala", country="India"))
        db.commit()

    # 3. Demo Profiles (idempotent: adds any missing profile)
    created_users = []
    for idx, p in enumerate(DEMO_PROFILES):
        existing = db.query(User).filter(User.mobile == p["mobile"]).first()
        if existing:
            created_users.append(existing)
            continue
        u = User(
            first_name=p["first_name"],
            last_name=p["last_name"],
            mobile=p["mobile"],
            mobile_verified=True,
            email=p["email"],
            email_verified=True,
            whatsapp=p["mobile"],
            whatsapp_verified=True,
            aadhar_verified=p["aadhar_verified"],
            agent_verified=p["agent_verified"],
            is_active=True,
            is_subscription_active=p["is_subscription_active"],
            password_hash=hash_password("Demo@123"),
            role="user",
            coin_balance=p["coin_balance"],
        )
        db.add(u)
        db.commit()
        db.refresh(u)

        img_list = [
            {
                "size": 240000,
                "name": f"profile_{i+1}.jpg",
                "path": url,
                "isProfileImage": i == 0,
                "isInReview": False,
                "isApproved": True,
            }
            for i, url in enumerate(p["photos"])
        ]

        prof = UserProfile(
            user_id=u.id,
            gender=p["gender"],
            date_of_birth=p["dob"],
            marital_status=p["marital_status"],
            city=p["city"],
            state=p["state"],
            country=p["country"],
            religion=p["religion"],
            caste=p["caste"],
            highest_qualification=p["qualification"],
            occupation=p["occupation"],
            annual_income=p["income"],
            height_mm=p["height_mm"],
            bio=p["bio"],
            personal_details={
                "dateOfBirth": p["dob"],
                "gender": p["gender"],
                "maritalStatus": p["marital_status"],
                "location": f"{p['city']}, {p['state']}",
            },
            address_details=[
                {
                    "addressType": "Current",
                    "city": p["city"],
                    "district": p["city"],
                    "state": p["state"],
                    "country": p["country"],
                }
            ],
            physique_details={
                "heightInMillimeter": p["height_mm"],
                "weightInGrams": p["weight_g"],
                "skinComplexion": "Wheatish",
                "bodyType": "Athletic",
                "bloodGroup": "O+",
                "haveDisability": False,
            },
            family_data={
                "familyType": "Nuclear",
                "familyClass": "Upper Middle Class",
                "familyValues": "Moderate",
                "familyDetails": [
                    {"relationship": "Father", "name": f"Mr. {p['last_name']}", "occupation": "Retired Officer", "isDeceased": False},
                    {"relationship": "Mother", "name": f"Mrs. {p['last_name']}", "occupation": "Homemaker", "isDeceased": False},
                ],
            },
            education_data={
                "highestQualification": p["qualification"],
                "qualifications": [
                    {"qualification": p["qualification"], "fieldOfStudy": "Core", "nameOfInstitution": "Premier University", "yearOfPassing": "2019"}
                ],
            },
            profession_details=[
                {
                    "type": "Private",
                    "sector": "Technology / Healthcare",
                    "designation": p["occupation"],
                    "company": "Leading Global Firm",
                    "location": p["city"],
                    "country": p["country"],
                    "annualIncome": p["income"],
                    "isVerified": True,
                }
            ],
            horoscope_details={
                "believeInHoroscope": True,
                "birthTime": "08:30 AM",
                "star": p["star"],
                "isSudhaJathakam": True,
                "dosham": p["dosham"],
            },
            culture_details={
                "nativeLanguage": "Malayalam" if p["state"] == "Kerala" else "Hindi",
                "knownLanguages": ["English", "Hindi"],
                "citizenship": ["India"],
                "countryOfResidence": p["country"],
            },
            religion_data={
                "religion": p["religion"],
                "caste": p["caste"],
                "subCaste": p["caste"],
            },
            habit_details={
                "eatingHabit": "Vegetarian" if idx % 2 == 0 else "Non-Vegetarian",
                "hobbies": ["Travel", "Music", "Reading"],
            },
            image_details=img_list,
            match_preferences={
                "fromAge": 23,
                "toAge": 34,
                "fromHeight": 1550,
                "toHeight": 1880,
                "religionSet": [p["religion"]],
                "withPhoto": True,
            },
            admin_control_details={
                "isProfilePubliclyVisible": True,
                "isInteractionEnabled": True,
                "isIdentityReviewed": p["aadhar_verified"],
                "isImageReviewed": True,
                "comment": "Verified profile",
            },
        )
        db.add(prof)
        db.commit()
        created_users.append(u)

    # 4. Rich Demo Interactions for Primary Demo Account (9876543211 - Ananya)
    ananya = db.query(User).filter(User.mobile == "9876543211").first()
    arjun = db.query(User).filter(User.mobile == "9876543212").first()
    rohan = db.query(User).filter(User.mobile == "9876543214").first()
    vikram = db.query(User).filter(User.mobile == "9876543216").first()
    siddharth = db.query(User).filter(User.mobile == "9876543218").first()
    kabir = db.query(User).filter(User.mobile == "9876543220").first()

    if ananya and arjun and rohan and vikram and siddharth and kabir:
        # Connection Requests (Incoming & Outgoing across Pending, Accepted, Rejected)
        pairs = [
            (arjun.id, ananya.id, "pending", "Hi Ananya, our families share similar values. Would love to connect!"),
            (siddharth.id, ananya.id, "accepted", "Looking forward to speaking with you and your family."),
            (vikram.id, ananya.id, "rejected", "Interested in connecting."),
            (ananya.id, rohan.id, "pending", "Hi Rohan, liked your profile!"),
            (ananya.id, kabir.id, "accepted", "Happy to connect!"),
        ]
        for s_id, r_id, st, msg in pairs:
            exists = db.query(ConnectionRequest).filter(
                ConnectionRequest.sender_id == s_id, ConnectionRequest.receiver_id == r_id
            ).first()
            if not exists:
                db.add(ConnectionRequest(sender_id=s_id, receiver_id=r_id, status=st, message=msg))

        # Shortlists
        for target in [arjun, rohan, siddharth]:
            if not db.query(Shortlist).filter(Shortlist.user_id == ananya.id, Shortlist.target_user_id == target.id).first():
                db.add(Shortlist(user_id=ananya.id, target_user_id=target.id))

        # Unlocked Contact
        if not db.query(ContactUnlock).filter(ContactUnlock.user_id == ananya.id, ContactUnlock.target_user_id == siddharth.id).first():
            db.add(ContactUnlock(user_id=ananya.id, target_user_id=siddharth.id))

        # Notifications
        if db.query(Notification).filter(Notification.user_id == ananya.id).count() < 2:
            db.add_all([
                Notification(user_id=ananya.id, title="New Connection Request", body="Arjun Menon sent you an interest request.", notif_type="request", is_read=False),
                Notification(user_id=ananya.id, title="Request Approved!", body="Kabir Gill accepted your connection request.", notif_type="request_update", is_read=False),
                Notification(user_id=ananya.id, title="Aadhar Verified", body="Your Aadhar identity badge is now live.", notif_type="info", is_read=True),
            ])

        # Coin Transactions
        if db.query(CoinTransaction).filter(CoinTransaction.user_id == ananya.id).count() < 2:
            db.add_all([
                CoinTransaction(user_id=ananya.id, amount=200, tx_type="purchase", description="Purchased Platinum Forever (150 + 50 bonus)"),
                CoinTransaction(user_id=ananya.id, amount=-10, tx_type="unlock_contact", description="Unlocked contact for Siddharth Iyer", target_user_id=siddharth.id),
            ])

    # 5. Admin Queries for Admin Portal testing
    if db.query(AdminQuery).count() < 2 and len(created_users) >= 4:
        db.add_all([
            AdminQuery(user_id=created_users[2].id, subject="Aadhar Verification Pending", category="verification", message="I uploaded my Aadhar details yesterday. Please verify my badge.", status="open"),
            AdminQuery(user_id=created_users[3].id, subject="Horoscope PDF Upload Help", category="support", message="How can I update my birth time in Jathakam?", status="resolved", admin_reply="You can update birth time under Personal Information's -> Horoscope."),
        ])

    db.commit()
