from court_check.domain.models import CourtsExtractBundle
from court_check.domain.ports import CauseListSnapshotRepositoryPort
from court_check.application.extract_all_courts import ExtractAllCourtsUseCase


class IngestAllCourtsToDbUseCase:
    """Runs live extractors and persists a new snapshot."""

    def __init__(
        self,
        extract_all: ExtractAllCourtsUseCase,
        snapshots: CauseListSnapshotRepositoryPort,
    ) -> None:
        self._extract_all = extract_all
        self._snapshots = snapshots

    def execute(self) -> CourtsExtractBundle:
        bundle = self._extract_all.execute()
        self._snapshots.save_bundle(bundle)
        return bundle
