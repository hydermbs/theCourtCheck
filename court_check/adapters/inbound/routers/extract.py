from typing import Annotated

from fastapi import APIRouter, Depends

from court_check.adapters.inbound.deps import get_extract_all_courts_use_case
from court_check.adapters.inbound.schemas import CourtsExtractResponse
from court_check.application.extract_all_courts import ExtractAllCourtsUseCase

# Mounted in api.py under /api/v1/cause-list and again at "" for GET/POST /extract.
router = APIRouter(tags=["cause-list"])


def _run_extract(use_case: ExtractAllCourtsUseCase) -> CourtsExtractResponse:
    bundle = use_case.execute()
    return CourtsExtractResponse(data=bundle)


@router.post("/extract", response_model=CourtsExtractResponse)
def extract_cause_list_post(
    use_case: Annotated[
        ExtractAllCourtsUseCase, Depends(get_extract_all_courts_use_case)
    ],
) -> CourtsExtractResponse:
    return _run_extract(use_case)


@router.get("/extract", response_model=CourtsExtractResponse)
def extract_cause_list_get(
    use_case: Annotated[
        ExtractAllCourtsUseCase, Depends(get_extract_all_courts_use_case)
    ],
) -> CourtsExtractResponse:
    return _run_extract(use_case)
