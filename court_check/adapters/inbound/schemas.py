from pydantic import BaseModel

from court_check.domain.models import CourtsExtractBundle


class CourtsExtractResponse(BaseModel):
    """API envelope: both courts under ``data``."""

    data: CourtsExtractBundle
