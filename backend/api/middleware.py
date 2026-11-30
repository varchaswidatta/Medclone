"""
HTTP Middleware and Global Exception Handlers for MedViTV2 API Gateway.
Provides request correlation IDs, execution timing, and secure error envelope sanitization.
"""

import uuid
import time
import datetime
import logging
from typing import Callable
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
from fastapi import FastAPI, HTTPException, status
from fastapi.exceptions import RequestValidationError

logger = logging.getLogger("medvitv2.api")


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """
    Assigns or propagates an X-Request-ID correlation header across the request lifecycle.
    """
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        req_id = request.headers.get("X-Request-ID")
        if not req_id:
            req_id = str(uuid.uuid4())
        request.state.request_id = req_id

        start_time = time.perf_counter()
        response = await call_next(request)
        elapsed_ms = (time.perf_counter() - start_time) * 1000.0

        response.headers["X-Request-ID"] = req_id
        response.headers["X-Process-Time-Ms"] = f"{elapsed_ms:.2f}"
        return response


def register_exception_handlers(app: FastAPI) -> None:
    """
    Attaches sanitized exception handlers conforming to the standard API error envelope.
    Ensures zero internal tracebacks or physical paths are leaked.
    """

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        req_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        code_map = {
            400: "BAD_REQUEST",
            401: "UNAUTHORIZED",
            403: "FORBIDDEN",
            404: "NOT_FOUND",
            409: "CONFLICT",
            413: "PAYLOAD_TOO_LARGE",
            415: "UNSUPPORTED_MEDIA_TYPE",
            422: "VALIDATION_ERROR",
            500: "INTERNAL_SERVER_ERROR",
            503: "SERVICE_UNAVAILABLE"
        }
        err_code = code_map.get(exc.status_code, "ERROR")

        return JSONResponse(
            status_code=exc.status_code,
            content={
                "status": "error",
                "data": None,
                "error": {
                    "code": err_code,
                    "message": str(exc.detail),
                    "request_id": req_id
                },
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
            },
            headers={"X-Request-ID": req_id}
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        req_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        # Sanitize validation error details
        sanitized_details = []
        for err in exc.errors():
            loc = " -> ".join([str(l) for l in err.get("loc", [])])
            msg = err.get("msg", "Invalid field value")
            sanitized_details.append(f"{loc}: {msg}")

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "status": "error",
                "data": None,
                "error": {
                    "code": "VALIDATION_FAILURE",
                    "message": "; ".join(sanitized_details) if sanitized_details else "Invalid request body or parameters",
                    "request_id": req_id
                },
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
            },
            headers={"X-Request-ID": req_id}
        )

    @app.exception_handler(Exception)
    async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        req_id = getattr(request.state, "request_id", str(uuid.uuid4()))
        logger.error(f"Unhandled internal server error [request_id={req_id}]: {exc}", exc_info=True)

        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "status": "error",
                "data": None,
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred during request processing. Please contact system administrator.",
                    "request_id": req_id
                },
                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
            },
            headers={"X-Request-ID": req_id}
        )
