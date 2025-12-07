from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from ..utils.logger import logger

class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        logger.info(f"{request.method} {request.url}")
        response = await call_next(request)
        return response
