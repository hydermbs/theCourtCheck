"""Lahore High Court HTML source — depends on the standalone `scraping` package only."""

from court_check.domain.models import CaseRow
from scraping.lahore_high_court.extract_cases import LahoreHighCourt


class LahoreCauseListExtractor:
    """Implements ``CauseListExtractorPort``; URL is fixed at construction."""

    def __init__(self, cause_list_url: str) -> None:
        self._cause_list_url = cause_list_url

    def extract(self) -> list[CaseRow]:
        client = LahoreHighCourt(self._cause_list_url)
        rows = client.main()
        return [CaseRow.model_validate(row) for row in rows]
