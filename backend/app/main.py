from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .database import Base, engine
from .routes import auth, patients, patient_app, risks
from . import models  # noqa: F401 ensures models registered

app = FastAPI(title="项目A 减重管理 Demo", version="0.1.0")

origins = ["*"] if settings.cors_origins == "*" else settings.cors_origins.split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)


app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(patient_app.router)
app.include_router(risks.router)


@app.get("/")
def root():
    return {"name": "项目A 减重管理 Demo", "status": "ok", "docs": "/docs"}
