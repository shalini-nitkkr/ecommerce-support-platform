"""FastAPI application entry point."""
import time
import uuid

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.routers import admin, auth, escalations, orders, refunds, tickets
from app.utils.errors import register_error_handlers
from app.utils.logging import configure_logging, get_logger

configure_logging()
log = get_logger("app.request")

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description=(
        "REST API for the e-commerce customer support platform. "
        "Authorize with a JWT from `POST /api/auth/login` (click **Authorize**). "
        "The backend is the final authority for authorization and refund eligibility."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Idempotency-Key"],
)
register_error_handlers(app)


@app.middleware("http")
async def request_middleware(request: Request, call_next):
    start = time.perf_counter()
    request_id = uuid.uuid4().hex[:12]
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    # Only metadata is logged: never headers, query strings or bodies.
    log.info("request", extra={"request_id": request_id, "method": request.method, "path": request.url.path,
                               "status": response.status_code, "ms": round((time.perf_counter() - start) * 1000, 1)})
    return response


for r in (auth.router, orders.router, tickets.router, refunds.router, escalations.router, admin.router):
    app.include_router(r)


@app.get("/api/health", tags=["Health"])
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
