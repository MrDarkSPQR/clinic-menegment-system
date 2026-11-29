from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
import models
from database import engine
from routers import patients, appointments, sync, clinics, doctors, auth, licenses

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Clinic Management System API",
    description="API для синхронізації записів та управління клінікою",
    version="0.1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"message": "Система працює! API готове до роботи."}

@app.get("/ping")
async def ping():
    return {"status": "ok", "service": "clinic-backend"}

@app.get("/favicon.ico", include_in_schema=False)
async def favicon():
    return Response(status_code=204)

app.include_router(patients.router)
app.include_router(appointments.router)
app.include_router(sync.router)
app.include_router(clinics.router)
app.include_router(doctors.router)
app.include_router(auth.router)
app.include_router(licenses.router)