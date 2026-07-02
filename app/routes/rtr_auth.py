from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.cfg_database import get_db
from app.schemas.sch_auth import LoginIn, TokenOut
from app.controllers import ctl_auth

router = APIRouter()

# 🟢 Soportamos ambas rutas: la correcta y la que tiene el bug del doble slash de Flutter
@router.post("/login", response_model=TokenOut)
@router.post("/auth/login", response_model=TokenOut)  # Captura si el router se salta el prefijo por el '//'
def login(data: LoginIn, db: Session = Depends(get_db)):
    # Imprimimos en consola para verificar qué está llegando desde el teléfono
    print(f"🔑 Intentando login para el empleado: {data.codigo_empleado}")

    result = ctl_auth.login(db, data.codigo_empleado, data.password)

    if result and result.get("_bloqueado"):
        raise HTTPException(
            status_code=423,
            detail=f"Cuenta bloqueada por intentos fallidos hasta {result['hasta']}",
        )
    if not result:
        raise HTTPException(status_code=401, detail="Credenciales invalidas")

    return result