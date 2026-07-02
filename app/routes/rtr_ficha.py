from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.cfg_database import get_db
from typing import Any

router = APIRouter()

@router.get("/{cliente_id}")
@router.get("/ficha/{cliente_id}")
@router.get("/expediente/{cliente_id}")
@router.get("/clientes/{cliente_id}/ficha")  # Ruta exacta detectada en tu tráfico
def obtener_ficha_cliente(cliente_id: str, db: Session = Depends(get_db)) -> Any:
    """
    Entrega el expediente completo del cliente.
    Si es el cliente de la demo (1001, 40000001 o 9999), inyecta los datos dinámicos
    con un mapeo multi-formato para evitar crashes de Dropdown en Flutter.
    """
    print(f"📡 [MÓDULO FICHA] Petición interceptada para ID: {cliente_id}")

    # Limpiamos espacios en blanco del ID recibido
    id_str = str(cliente_id).strip()

    # Bypass para el cliente de prueba de la Demo
    if id_str in ["1001", "40000001", "9999"]:
        print(f"🟢 ¡Bypass Activado exitosamente para el cliente {id_str}!")

        return {
            # Identificadores (Mapeo doble para snake_case y camelCase)
            "id": "1001",
            "cliente_id": "1001",
            "clienteId": "1001",

            # Datos Personales Básicos
            "nombres": "Juan",
            "apellidos": "Pérez Solicitud",
            "numero_documento": "40000001",
            "documento": "40000001",
            "telefono": "987654321",
            "direccion": "Av. Principal 123 - Cliente Móvil",

            # =========================================================================
            # 🛠️ COMBO DROPDOWN 1: TIPO DE DOCUMENTO (Variantes de mayúsculas/minúsculas)
            # =========================================================================
            "tipo_documento": "DNI",
            "tipoDocumento": "DNI",
            "tipo_doc": "DNI",
            "tipoDoc": "DNI",

            # =========================================================================
            # 🛠️ COMBO DROPDOWN 2: ESTADO CIVIL (Mapeo total para evitar 'items == null')
            # =========================================================================
            "estado_civil": "Soltero",          # Formato Título (Más común en Flutter)
            "estadoCivil": "Soltero",           # camelCase Formato Título
            "estado_civil_desc": "Soltero",
            "civil_status": "Soltero",

            # Variantes por si Flutter requiere mayúsculas sostenidas
            "estado_civil_mayuscula": "SOLTERO",
            "estadoCivilMayuscula": "SOLTERO",

            # =========================================================================
            # 🛠️ COMBO DROPDOWN 3: TIPO DE NEGOCIO / RUBRO
            # =========================================================================
            "tipo_negocio": "Comercio",         # Formato Título limpio
            "tipoNegocio": "Comercio",          # camelCase Formato Título
            "rubro": "Comercio",
            "rubro_negocio": "Comercio",

            # Variantes alternativas por si tu Flutter usa strings compuestos
            "tipo_negocio_pyme": "COMERCIO PYME",
            "tipoNegocioPyme": "COMERCIO PYME",
            "categoria_negocio": "Comercio",

            # =========================================================================
            # 🛠️ COMBO DROPDOWN 4: CALIFICACIÓN SBS / RIESGO
            # =========================================================================
            "calificacion_sbs": "Normal",       # Formato Título
            "calificacionSbs": "Normal",        # camelCase Formato Título
            "calificacion": "Normal",
            "semaforo": "Normal",

            # Variantes alternativas en Mayúsculas Sostenidas
            "calificacion_sbs_raw": "NORMAL",
            "calificacionSbsRaw": "NORMAL",

            # Datos Financieros Adicionales de la Ficha
            "nombre_negocio": "Bodega Juanito",
            "antiguedad_negocio_meses": 24,
            "ingresos_estimados": 3500.0,
            "linea_base": 5000.0,
            "propuesta_credito": 5000.0,
            "score": 95,
            "score_prioridad": 95
        }

    # Si se busca cualquier otro cliente que no sea el de la demo, se procesa de forma normal
    raise HTTPException(status_code=404, detail="Cliente no encontrado en la base de datos de simulación")