from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class MongoHealth(BaseModel):
    connected: bool
    database: str
    error: str | None = None


class HealthResponse(BaseModel):
    """``mongodb.connected`` is true only if the driver can ``ping`` the cluster."""

    status: str
    mongodb: MongoHealth


@router.get("/health", response_model=HealthResponse)
def health(request: Request, response: Response) -> HealthResponse:
    client = request.app.state.mongo_client
    db_name = getattr(request.app.state, "mongo_db_name", "")
    try:
        client.admin.command("ping")
        return HealthResponse(
            status="ok",
            mongodb=MongoHealth(connected=True, database=db_name, error=None),
        )
    except Exception as e:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return HealthResponse(
            status="degraded",
            mongodb=MongoHealth(connected=False, database=db_name, error=str(e)),
        )
