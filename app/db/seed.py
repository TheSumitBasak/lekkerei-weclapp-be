from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.models.access import Access
from app.models.user import User

DEFAULT_ACCESSES = [
    {"name": "Quotation", "url": "/dashboard/quotations"},
    {"name": "Quotation Template", "url": "/dashboard/quotations/templates"},
    {"name": "Users", "url": "/dashboard/settings/users"},
    {"name": "Events", "url": "/dashboard/settings/events"},
    {"name": "Units", "url": "/dashboard/settings/article-units"},
    {"name": "Taxes", "url": "/dashboard/settings/taxes"},
    {"name": "Sales Channels", "url": "/dashboard/settings/sales-channels"},
]


def seed_default_accesses():
    db: Session = SessionLocal()
    try:
        existing_count = db.query(Access).count()
        if existing_count > 0:
            return

        for access_data in DEFAULT_ACCESSES:
            access = Access(**access_data)
            db.add(access)

        db.commit()
        print(f"Seeded {len(DEFAULT_ACCESSES)} default accesses")
    except Exception as e:
        db.rollback()
        print(f"Error seeding default accesses: {e}")
    finally:
        db.close()


def seed_admin_user():
    db: Session = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == "sumitbasak108@gmail.com").first()
        if existing:
            return

        all_accesses = db.query(Access).all()
        user = User(
            first_name="Sumit",
            last_name="Basak",
            email="sumitbasak108@gmail.com",
            password="10820756",
            accesses=all_accesses,
        )
        db.add(user)
        db.commit()
        print("Seeded admin user: sumitbasak108@gmail.com")
    except Exception as e:
        db.rollback()
        print(f"Error seeding admin user: {e}")
    finally:
        db.close()
