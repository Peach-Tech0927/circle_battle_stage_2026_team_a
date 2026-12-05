from fastapi import FastAPI
from workers import asgi

app = FastAPI(title="対面活動自動化 bot")
Default = asgi.entrypoint(app)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
