from court_check.domain.models import CourtsExtractBundle
from court_check.domain.ports import CauseListExtractorPort, SindhCauseListExtractorPort


class ExtractAllCourtsUseCase:
    """Runs Lahore HTML and Sindh PDF extractors and returns a single bundle."""

    def __init__(
        self,
        lahore: CauseListExtractorPort,
        sindh: SindhCauseListExtractorPort,
    ) -> None:
        self._lahore = lahore
        self._sindh = sindh

    def execute(self) -> CourtsExtractBundle:
        return CourtsExtractBundle(
            lahore_high_court=self._lahore.extract(),
            sindh_high_court=self._sindh.extract(),
        )
