from typing import Annotated

from fastapi import APIRouter, Depends

from court_check.adapters.inbound.deps import get_ingest_all_courts_to_db_use_case
from court_check.adapters.inbound.schemas import CourtsExtractResponse
from court_check.application.ingest_all_courts_to_db import IngestAllCourtsToDbUseCase

router = APIRouter(tags=["cause-list"])


@router.post("/ingest", response_model=CourtsExtractResponse)
def ingest_cause_list_post(
    use_case: Annotated[
        IngestAllCourtsToDbUseCase, Depends(get_ingest_all_courts_to_db_use_case)
    ],
) -> CourtsExtractResponse:
    bundle = use_case.execute()
    return CourtsExtractResponse(data=bundle)
