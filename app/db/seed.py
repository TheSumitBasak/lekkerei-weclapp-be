import logging
import os

from sqlalchemy.orm import Session
from app.db.session import SessionLocal
from app.models.access import Access
from app.models.user import User

logger = logging.getLogger(__name__)

DEFAULT_ACCESSES = [
    {"name": "Quotation", "url": "/dashboard/quotations"},
    {"name": "Quotation Template", "url": "/dashboard/quotations/templates"},
    {"name": "Users", "url": "/dashboard/settings/users"},
    {"name": "Events", "url": "/dashboard/settings/events"},
    {"name": "Units", "url": "/dashboard/settings/article-units"},
    {"name": "Taxes", "url": "/dashboard/settings/taxes"},
    {"name": "Sales Channels", "url": "/dashboard/settings/sales-channels"},
    {"name": "Number Range", "url": "/dashboard/settings/number-ranges"},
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
        logger.info("Seeded %d default accesses", len(DEFAULT_ACCESSES))
    except Exception as e:
        db.rollback()
        logger.error("Error seeding default accesses: %s", e)
    finally:
        db.close()


def seed_admin_user():
    """Create the initial admin user from environment variables.

    Required env vars: ADMIN_EMAIL, ADMIN_PASSWORD
    Optional env vars: ADMIN_FIRST_NAME, ADMIN_LAST_NAME
    """
    admin_email = os.environ.get("ADMIN_EMAIL")
    admin_password = os.environ.get("ADMIN_PASSWORD")

    if not admin_email or not admin_password:
        logger.warning(
            "ADMIN_EMAIL and ADMIN_PASSWORD env vars are not set — skipping admin user seed."
        )
        return

    db: Session = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == admin_email).first()
        if existing:
            return

        all_accesses = db.query(Access).all()
        user = User(
            first_name=os.environ.get("ADMIN_FIRST_NAME", "Admin"),
            last_name=os.environ.get("ADMIN_LAST_NAME", "User"),
            email=admin_email,
            password=admin_password,  # bcrypt hashed by User.before_insert event
            accesses=all_accesses,
        )
        db.add(user)
        db.commit()
        logger.info("Seeded admin user: %s", admin_email)
    except Exception as e:
        db.rollback()
        logger.error("Error seeding admin user: %s", e)
    finally:
        db.close()
