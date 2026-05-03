"""Sindh Service Tribunal PDF cause lists — depends on the ``scraping`` package only."""

from court_check.domain.models import SindhCaseRow
from scraping.sindh_high_court.extract_cases import SindhHighCourt


_DEFAULT_SINDH_API_URL = (
    "https://sstsindh.gov.pk/admin/api/causelist.php?"
    "action=getCauseList&start=0&noOfRecords=20&keyword="
)


class SindhCauseListExtractor:
    """Fetches the causelist index, downloads each PDF, and parses rows."""

    def __init__(self, api_url: str | None = None) -> None:
        self._api_url = api_url or _DEFAULT_SINDH_API_URL

    def extract(self) -> list[SindhCaseRow]:
        client = SindhHighCourt(self._api_url)
        response = client.extract_response()
        pdf_names = client.extract_pdf_names(response)
        rows: list[SindhCaseRow] = []
        for pdf_name in pdf_names:
            for raw in client.extract_cases_for_pdf_name(pdf_name):
                rows.append(SindhCaseRow.model_validate(raw))
        return rows
