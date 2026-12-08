from fastapi import FastAPI

from .database import Base, engine
from . import models  # noqa: F401  (registers tables)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="University Lost & Found Portal")


@app.get("/health")
def health():
    return {"status": "ok"}
