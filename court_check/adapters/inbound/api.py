from fastapi import FastAPI

from court_check.adapters.inbound.routers.extract import router as extract_router
from court_check.application.extract_all_courts import ExtractAllCourtsUseCase


def create_app(*, extract_all_courts_use_case: ExtractAllCourtsUseCase) -> FastAPI:
    app = FastAPI(
        title="TheCourtCheck",
        description="Cause-list extraction API; source is wired at the composition root.",
        version="0.1.0",
    )
    app.state.extract_all_courts_use_case = extract_all_courts_use_case
    app.include_router(extract_router, prefix="/api/v1/cause-list")
    # Convenience alias (e.g. GET /extract?url=...) — hidden from OpenAPI to avoid duplicates
    app.include_router(extract_router, prefix="", include_in_schema=False)
    return app
