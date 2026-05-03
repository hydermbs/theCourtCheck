from court_check.domain.models import CaseRow
from court_check.domain.ports import CauseListExtractorPort


class ExtractCauseListUseCase:
    """Application service: run extraction using the configured source."""

    def __init__(self, extractor: CauseListExtractorPort) -> None:
        self._extractor = extractor

    def execute(self) -> list[CaseRow]:
        return self._extractor.extract()
