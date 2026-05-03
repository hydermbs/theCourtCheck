"""MongoDB persistence for ``CourtsExtractBundle`` snapshots."""

from pymongo import DESCENDING, MongoClient
from pymongo.database import Database

from court_check.adapters.outbound.mongo.snapshot_document import CauseListSnapshotDocument
from court_check.domain.models import CourtsExtractBundle

CAUSE_LIST_SNAPSHOTS = "cause_list_snapshots"


class MongoCauseListRepository:
    """Stores each ingest as one document; reads the newest by ``created_at``."""

    def __init__(self, db: Database) -> None:
        self._col = db[CAUSE_LIST_SNAPSHOTS]
        self._indexes_ensured = False

    @classmethod
    def from_client(cls, client: MongoClient, db_name: str) -> "MongoCauseListRepository":
        return cls(client[db_name])

    def _ensure_indexes(self) -> None:
        if self._indexes_ensured:
            return
        self._col.create_index([("created_at", DESCENDING)])
        self._indexes_ensured = True

    def save_bundle(self, bundle: CourtsExtractBundle) -> None:
        self._ensure_indexes()
        doc = CauseListSnapshotDocument(
            lahore_high_court=bundle.lahore_high_court,
            sindh_high_court=bundle.sindh_high_court,
        )
        self._col.insert_one(doc.model_dump())

    def get_latest_bundle(self) -> CourtsExtractBundle | None:
        self._ensure_indexes()
        raw = self._col.find_one(sort=[("created_at", DESCENDING)])
        if raw is None:
            return None
        raw.pop("_id", None)
        raw.pop("created_at", None)
        return CourtsExtractBundle.model_validate(raw)
