from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from court_check.adapters.inbound.deps import get_stored_cause_list_use_case
from court_check.adapters.inbound.schemas import CourtsExtractResponse
from court_check.application.get_stored_cause_list import GetStoredCauseListUseCase

_NO_SNAPSHOT_DETAIL = (
    "No cause list snapshot in the database. "
    "Run the extract ingest job (from repo root: python -m extract.run_ingest) first."
)

# Mounted in api.py under /api/v1/cause-list and again at "" for GET/POST /extract.
router = APIRouter(tags=["cause-list"])


def _run_extract(use_case: GetStoredCauseListUseCase) -> CourtsExtractResponse:
    bundle = use_case.execute()
    if bundle is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=_NO_SNAPSHOT_DETAIL,
        )
    return CourtsExtractResponse(data=bundle)


@router.post("/extract", response_model=CourtsExtractResponse)
def extract_cause_list_post(
    use_case: Annotated[
        GetStoredCauseListUseCase, Depends(get_stored_cause_list_use_case)
    ],
) -> CourtsExtractResponse:
    return _run_extract(use_case)


@router.get("/extract", response_model=CourtsExtractResponse)
def extract_cause_list_get(
    use_case: Annotated[
        GetStoredCauseListUseCase, Depends(get_stored_cause_list_use_case)
    ],
) -> CourtsExtractResponse:
    return _run_extract(use_case)
