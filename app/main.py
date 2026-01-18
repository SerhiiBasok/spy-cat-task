from fastapi import FastAPI

from app.routers import cats, missions, targets

app = FastAPI(title="Spy Cat Agency API", version="1.0.0")

app.include_router(cats.router)
app.include_router(missions.router)
app.include_router(targets.router)


@app.get("/health")
def health():
    return {"status": "ok"}
