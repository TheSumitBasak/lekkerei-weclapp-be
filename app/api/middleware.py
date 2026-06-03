from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from app.core.security import decode_access_token


class VerifyUserMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.method == "OPTIONS" or request.url.path.startswith("/api/v1/auth") or request.url.path.startswith("/api/v1/quotations/customer") or request.url.path.startswith("/docs") or request.url.path.startswith("/openapi.json"):
            return await call_next(request)

        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return JSONResponse({"detail": "Not authenticated"}, status_code=401)

        parts = auth_header.split(" ", 1)
        if len(parts) != 2 or not parts[1]:
            return JSONResponse({"detail": "Not authenticated"}, status_code=401)
        token = parts[1]
        user_id = decode_access_token(token)

        if not user_id:
            return JSONResponse({"detail": "Invalid or expired token"}, status_code=401)

        request.state.user_id = user_id

        response = await call_next(request)
        return response
