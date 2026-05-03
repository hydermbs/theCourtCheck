"""ASGI entry for ``uvicorn main:app`` (e.g. Render). Real wiring lives in ``api.main``."""

from api.main import app

__all__ = ["app"]
