"""Composition root: wire concrete sources into the hexagonal app.

Set ``CAUSE_LIST_URL`` / ``SINDH_CAUSE_LIST_API_URL`` to override defaults.
"""

import os

from court_check.adapters.inbound.api import create_app
from court_check.application.extract_all_courts import ExtractAllCourtsUseCase
from lahore_source.extractor import LahoreCauseListExtractor
from sindh_source.extractor import SindhCauseListExtractor

_DEFAULT_CAUSE_LIST_URL = (
    "https://data.lhc.gov.pk/dynamic/cause_list_regular_result.php?"
    "weekDay=&courtName=All%20Courts&color=All&location=All&bench=&caseNumber="
    "&lawyerCode=&lawyerName=&partyName=&lawyer_cnic=&lawyer_mobile=&t=1777736023959"
)

_DEFAULT_SINDH_API_URL = (
    "https://sstsindh.gov.pk/admin/api/causelist.php?"
    "action=getCauseList&start=0&noOfRecords=20&keyword="
)

_cause_list_url = os.environ.get("CAUSE_LIST_URL", _DEFAULT_CAUSE_LIST_URL)
_sindh_api_url = os.environ.get("SINDH_CAUSE_LIST_API_URL", _DEFAULT_SINDH_API_URL)

app = create_app(
    extract_all_courts_use_case=ExtractAllCourtsUseCase(
        LahoreCauseListExtractor(_cause_list_url),
        SindhCauseListExtractor(_sindh_api_url),
    ),
)

__all__ = ["app"]
