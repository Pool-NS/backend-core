from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.cfg_database import get_db
from typing import Any
from sqlalchemy import text

router = APIRouter()

@router.get("")
@router.get("/")
def obtener_cartera_vendedor(fecha: str | None = None, db: Session = Depends(get_db)) -> Any:
    """
    Retorna la cartera de clientes asegurando que contenga las llaves exactas
    que los DropdownButton de Flutter exigen al renderizar el paso 2 de la solicitud.
    """
    print(f"📡 ¡Ruta Cartera alcanzada! Filtro fecha: {fecha}. Inyectando datos limpios.")

    # Retornamos una lista con los clientes de prueba (incluyendo a María y Juan)
    # blindados con el 'tipo_negocio' exacto.
    return [
        {
            "id": "1001",
            "cliente_id": "1001",
            "clienteId": "1001",
            "nombres": "María",
            "apellidos": "Claudia Solicitante",
            "numero_documento": "47778889",
            "documento": "47778889",
            "tipo_documento": "DNI",
            "telefono": "999888777",

            # 🎯 EL PARCHE CRÍTICO PARA EL BOTÓN SIGUIENTE:
            "tipo_negocio": "Comercio Pyme",
            "tipoNegocio": "Comercio Pyme",

            "calificacion_sbs": "Normal",
            "estado_civil": "Soltero",
            "grado_instruccion": "Secundaria",
            "score_prioridad": 95
        },
        {
            "id": "40000001",
            "cliente_id": "40000001",
            "clienteId": "40000001",
            "nombres": "Juan",
            "apellidos": "Pérez Solicitud",
            "numero_documento": "40000001",
            "documento": "40000001",
            "tipo_documento": "DNI",
            "telefono": "987654321",
            "tipo_negocio": "Comercio Pyme",
            "tipoNegocio": "Comercio Pyme",
            "calificacion_sbs": "Normal",
            "estado_civil": "Soltero",
            "grado_instruccion": "Secundaria",
            "score_prioridad": 95
        }
    ]