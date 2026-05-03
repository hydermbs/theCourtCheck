from typing import Protocol

from court_check.domain.models import CaseRow, CourtsExtractBundle, SindhCaseRow


class CauseListExtractorPort(Protocol):
    """Outbound port: fetch configured cause-list HTML and parse into rows."""

    def extract(self) -> list[CaseRow]:
        ...


class SindhCauseListExtractorPort(Protocol):
    """Outbound port: fetch Sindh tribunal PDF index and parse into rows."""

    def extract(self) -> list[SindhCaseRow]:
        ...


class CauseListSnapshotRepositoryPort(Protocol):
    """Outbound port: persist and read aggregated cause-list snapshots."""

    def save_bundle(self, bundle: CourtsExtractBundle) -> None:
        ...

    def get_latest_bundle(self) -> CourtsExtractBundle | None:
        ...
