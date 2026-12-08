import events_get

from fastapi import FastAPI, HTTPException, Request
from workers import asgi

app = FastAPI(title="対面活動自動化 bot")
Default = asgi.entrypoint(app)

app.include_router(events_get.router) 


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
