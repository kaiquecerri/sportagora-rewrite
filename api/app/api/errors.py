from fastapi.responses import JSONResponse
from starlette.background import BackgroundTask


def too_many_response(retry_after: int, background: BackgroundTask | None = None) -> JSONResponse:
    minutes = max(1, -(-retry_after // 60))
    return JSONResponse(
        status_code=429,
        content={"detail": f"Muitas tentativas. Tente novamente em {minutes} min."},
        headers={"Retry-After": str(retry_after)},
        background=background,
    )
