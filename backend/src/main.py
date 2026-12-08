from fastapi import FastAPI, HTTPException, Request
from workers import asgi

from schedules import router as schedules_router

app = FastAPI(title="対面活動自動化 bot")
app.include_router(schedules_router)
Default = asgi.entrypoint(app)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
async def database_health(request: Request) -> dict[str, str]:
    try:
        result = await request.scope["env"].DB.prepare("SELECT 1 AS healthy").first("healthy")
    except Exception:
        raise HTTPException(status_code=503, detail="D1 connection failed") from None

    if result != 1:
        raise HTTPException(status_code=503, detail="D1 health check failed")

    return {"status": "ok"}
