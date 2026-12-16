"""Error type shared by api.py and the transports (HTTP 422 in FastAPI)."""
from __future__ import annotations


class ApiError(ValueError):
    def __init__(self, code: str, message: str, field: str | None = None):
        super().__init__(message)
        self.code, self.field = code, field

    def as_dict(self) -> dict:
        return {"error": {"code": self.code, "message": str(self), "field": self.field}}
