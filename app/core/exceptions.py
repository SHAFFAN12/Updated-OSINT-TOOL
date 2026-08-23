"""
Custom exception hierarchy for the backend.

All exceptions raised by services/collectors/providers should be one of
these (or a subclass), so the API layer can translate them into a
consistent, safe error response:

{
    "success": false,
    "error": {
        "code": "COLLECTOR_ERROR",
        "message": "Reddit collection failed"
    }
}

Never let a raw exception (with stack trace / internals) leak to the
client. Detailed context is logged server-side via core/logging.py.
"""
from __future__ import annotations


class AppError(Exception):
    """Base class for all application-level errors."""

    code: str = "INTERNAL_ERROR"
    status_code: int = 500

    def __init__(self, message: str, *, code: str | None = None, status_code: int | None = None):
        super().__init__(message)
        self.message = message
        if code:
            self.code = code
        if status_code:
            self.status_code = status_code


class NotFoundError(AppError):
    code = "NOT_FOUND"
    status_code = 404


class ValidationError(AppError):
    code = "VALIDATION_ERROR"
    status_code = 422


class KeywordServiceError(AppError):
    code = "KEYWORD_SERVICE_ERROR"
    status_code = 502


class CollectorError(AppError):
    code = "COLLECTOR_ERROR"
    status_code = 502


class ProcessingError(AppError):
    code = "PROCESSING_ERROR"
    status_code = 502


class AnalysisError(AppError):
    code = "ANALYSIS_ERROR"
    status_code = 502


class DatabaseError(AppError):
    code = "DATABASE_ERROR"
    status_code = 500


class SearchNotFoundError(NotFoundError):
    code = "SEARCH_NOT_FOUND"


class ContentNotFoundError(NotFoundError):
    code = "CONTENT_NOT_FOUND"
