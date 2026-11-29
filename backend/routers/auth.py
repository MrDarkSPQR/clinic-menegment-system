from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import models, schemas
from database import get_db

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post("/register", response_model=schemas.UserResponse)
def register_user(user: schemas.UserRegister, db: Session = Depends(get_db)):
    clinic = db.query(models.Clinic).filter(models.Clinic.uuid == user.clinic_uuid).first()
    if not clinic:
        raise HTTPException(status_code=404, detail="Клініку не знайдено")

    existing_user = db.query(models.User).filter(models.User.username == user.username).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Користувач із таким логіном уже існує")

    db_user = models.User(
        clinic_uuid=user.clinic_uuid,
        username=user.username,
        role=user.role,
    )
    db_user.set_password(user.password)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


@router.post("/login", response_model=schemas.UserResponse)
def login_user(credentials: schemas.UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.username == credentials.username).first()
    if not db_user or not db_user.is_active or not db_user.verify_password(credentials.password):
        raise HTTPException(status_code=401, detail="Невірний логін або пароль")
    return db_user