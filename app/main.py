import logging
from app.api.v1.number_range import number_range_router
from contextlib import asynccontextmanager
from fastapi import FastAPI

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
from starlette.middleware.cors import CORSMiddleware
from app.api.v1.router import router as v1_router
from app.api.v1.auth import auth_router
from app.api.v1.event import event_router
from app.api.v1.sales_channel import sales_channel_router
from app.api.v1.tax import tax_router
from app.api.v1.unit import unit_router
from app.api.v1.user import user_router
from app.api.v1.profile import profile_router
from app.api.v1.access import access_router
from app.api.v1.weclapp_sync import weclapp_sync_router
from app.api.v1.customer import customer_router
from app.api.v1.article import article_router
from app.api.v1.sales_quotation import sales_quotation_router, sales_quotation_customer_router
from app.api.v1.sales_quotation_template import sales_quotation_template_router
from app.api.middleware import VerifyUserMiddleware
from app.db.session import Base, engine
from app.db.seed import seed_default_accesses, seed_admin_user
from app.core.config import settings

# Import all models so Base.metadata knows about them
import app.models  # noqa


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        Base.metadata.create_all(bind=engine)
        seed_default_accesses()
        seed_admin_user()
    except Exception as e:
        print(f"Error occurred: {e}")
    finally:
        yield

app = FastAPI(title="Lekkerei WeClappe BE", lifespan=lifespan)

app.add_middleware(VerifyUserMiddleware)

# CORS origins are read from the CORS_ORIGINS setting (comma-separated).
# Example .env: CORS_ORIGINS=https://app.lekkerei.de,http://localhost:3000
_cors_origins = [o.strip() for o in settings.CORS_ORIGINS.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(event_router, prefix="/api/v1/events", tags=["Events"])
app.include_router(sales_channel_router, prefix="/api/v1/sales-channels", tags=["Sales Channels"])
app.include_router(tax_router, prefix="/api/v1/taxes", tags=["Taxes"])
app.include_router(unit_router, prefix="/api/v1/units", tags=["Units"])
app.include_router(user_router, prefix="/api/v1/users", tags=["Users"])
app.include_router(profile_router, prefix="/api/v1/profile", tags=["Profile"])
app.include_router(access_router, prefix="/api/v1/accesses", tags=["Accesses"])
app.include_router(weclapp_sync_router, prefix="/api/v1/sync", tags=["Weclapp Sync"])
app.include_router(customer_router, prefix="/api/v1/customers", tags=["Customers"])
app.include_router(article_router, prefix="/api/v1/articles", tags=["Articles"])
app.include_router(sales_quotation_router, prefix="/api/v1/quotations", tags=["Sales Quotations"])
app.include_router(sales_quotation_customer_router, prefix="/api/v1/quotations/customer", tags=["Sales Quotations - Customer"])
app.include_router(number_range_router, prefix="/api/v1/number-ranges", tags=["Number Ranges"])
app.include_router(sales_quotation_template_router, prefix="/api/v1/quotation-templates", tags=["Quotation Templates"])

