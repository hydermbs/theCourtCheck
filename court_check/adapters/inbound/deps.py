from fastapi import Request

from court_check.application.get_stored_cause_list import GetStoredCauseListUseCase
from court_check.application.ingest_all_courts_to_db import IngestAllCourtsToDbUseCase


def get_stored_cause_list_use_case(request: Request) -> GetStoredCauseListUseCase:
    uc = getattr(request.app.state, "get_stored_cause_list_use_case", None)
    if uc is None:
        raise RuntimeError(
            "get_stored_cause_list_use_case missing on app.state; "
            "wire it in create_app(...) at the composition root (e.g. api/main.py)."
        )
    return uc


def get_ingest_all_courts_to_db_use_case(request: Request) -> IngestAllCourtsToDbUseCase:
    uc = getattr(request.app.state, "ingest_all_courts_to_db_use_case", None)
    if uc is None:
        raise RuntimeError(
            "ingest_all_courts_to_db_use_case missing on app.state; "
            "wire it in create_app(...) at the composition root (e.g. api/main.py), "
            "or use the standalone extract job."
        )
    return uc
