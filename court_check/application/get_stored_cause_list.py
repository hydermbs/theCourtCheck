from court_check.domain.models import CourtsExtractBundle
from court_check.domain.ports import CauseListSnapshotRepositoryPort


class GetStoredCauseListUseCase:
    """Returns the latest snapshot from storage, or ``None`` if none exist."""

    def __init__(self, snapshots: CauseListSnapshotRepositoryPort) -> None:
        self._snapshots = snapshots

    def execute(self) -> CourtsExtractBundle | None:
        return self._snapshots.get_latest_bundle()
