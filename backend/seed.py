from database import SessionLocal, engine
import models


def seed_database():
    models.Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(models.Clinic).first():
            print("База даних уже містить записи. Наповнення пропущено.")
            return

        clinic_main = models.Clinic(
            name="Медичний центр «МедПлюс»",
            address="вул. Собранецька, 45",
        )
        clinic_private = models.Clinic(
            name="Приватний кабінет д-ра Мельника",
            address="вул. Корзо, 12",
        )
        db.add_all([clinic_main, clinic_private])
        db.flush()

        doctors = [
            models.Doctor(
                clinic_uuid=clinic_main.uuid,
                full_name="Д-р Ковальчук Олена Іванівна",
                specialty="Отоларинголог",
            ),
            models.Doctor(
                clinic_uuid=clinic_main.uuid,
                full_name="Д-р Бондаренко Тарас Петрович",
                specialty="Терапевт",
            ),
            models.Doctor(
                clinic_uuid=clinic_private.uuid,
                full_name="Д-р Мельник Андрій Васильович",
                specialty="Стоматолог",
            ),
        ]
        db.add_all(doctors)

        admin_user = models.User(
            clinic_uuid=clinic_main.uuid,
            username="admin",
            role="admin",
        )
        admin_user.set_password("admin123")
        db.add(admin_user)

        db.commit()
        print("Тестові дані успішно створено:")
        print(f"1. {clinic_main.name} -> UUID: {clinic_main.uuid}")
        print(f"2. {clinic_private.name} -> UUID: {clinic_private.uuid}")
        print("Логін адміністратора: admin / Пароль: admin123")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()