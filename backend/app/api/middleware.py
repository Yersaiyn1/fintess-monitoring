"""
Access logging middleware for trainer-facing endpoints.
Logs every trainer request to Access_Log table.
"""
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from app.db.session import AsyncSessionLocal
from app.models.access_log import AccessLog
from app.core.security import decode_access_token
import logging


logger = logging.getLogger(__name__)

TRAINER_ENDPOINT_PREFIX = "/api/v1/trainer"


class TrainerAccessLogMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)

        # Only log trainer-facing endpoints
        if (not request.url.path.startswith(TRAINER_ENDPOINT_PREFIX)
                or request.method != "GET" or response.status_code != 200):
            return response

        authorization = request.headers.get("authorization", "")
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            return response
        try:
            trainer_id = decode_access_token(token, expected_role="trainer")
            path_parts = request.url.path.strip("/").split("/")
            member_path = path_parts[:4] in (["api", "v1", "trainer", "members"], ["api", "v1", "trainer", "patients"])
            user_id = int(path_parts[4]) if len(path_parts) == 6 and member_path and path_parts[5] in ("readings", "progress") else None
        except (ValueError, IndexError):
            return response

        if trainer_id is None or user_id is None:
            return response

        result_str = "GRANTED"

        try:
            async with AsyncSessionLocal() as session:
                log_entry = AccessLog(
                    trainer_id=trainer_id,
                    user_id=user_id,
                    endpoint=str(request.url.path),
                    result=result_str,
                )
                session.add(log_entry)
                await session.commit()
        except Exception as exc:
            logger.exception("Failed to write access log: %s", exc)

        return response
