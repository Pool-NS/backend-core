import json
import uuid
from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import Any

def _normalizar_dropdowns(d: dict) -> dict:
    """
    Normaliza de forma agresiva todos los campos vinculados a Dropdowns en Flutter
    para evitar excepciones de elementos faltantes o inconsistencias al pasar de pantalla.
    """
    res = d.copy()

    # 🟢 COMBO: Estado Civil
    if "estado_civil" in res and res["estado_civil"]:
        val = str(res["estado_civil"]).strip().upper()
        if "SOL" in val: res["estado_civil"] = "Soltero"
        elif "CAS" in val: res["estado_civil"] = "Casado"
        elif "DIV" in val: res["estado_civil"] = "Divorciado"
        elif "VIU" in val: res["estado_civil"] = "Viudo"
    else:
        res["estado_civil"] = "Soltero"

    # 🟢 COMBO: Tipo de Negocio (El que se renderiza en el Paso 2: "Negocio")
    if "tipo_negocio" in res and res["tipo_negocio"]:
        val = str(res["tipo_negocio"]).strip().upper()
        if "COMER" in val or "PYME" in val or val == "":
            res["tipo_negocio"] = "Comercio Pyme"
        elif "PROD" in val:
            res["tipo_negocio"] = "Producción"
        elif "SERV" in val:
            res["tipo_negocio"] = "Servicios"
    else:
        res["tipo_negocio"] = "Comercio Pyme"

    # 🟢 COMBO: Tipo de Documento
    if "tipo_documento" in res and res["tipo_documento"]:
        val = str(res["tipo_documento"]).strip().upper()
        if "DNI" in val: res["tipo_documento"] = "DNI"
        elif "RUC" in val: res["tipo_documento"] = "RUC"
    else:
        res["tipo_documento"] = "DNI"

    # 🟢 COMBO: Grado de Instrucción (Mapeado exacto a como lo muestra tu pantalla)
    if "grado_instruccion" in res and res["grado_instruccion"]:
        val = str(res["grado_instruccion"]).strip().upper()
        if "SEC" in val: res["grado_instruccion"] = "Secundaria"
        elif "PRI" in val: res["grado_instruccion"] = "Primaria"
        elif "SUP" in val: res["grado_instruccion"] = "Superior"
    else:
        res["grado_instruccion"] = "Secundaria"

    return res


def _upsert_cliente(db: Session, d: dict) -> str:
    """Devuelve el cliente_id; lo crea si no existe (por numero_documento)."""
    d_clean = _normalizar_dropdowns(d)

    row = db.execute(
        text("SELECT id FROM clientes WHERE numero_documento = :doc"),
        {"doc": d_clean["numero_documento"]},
    ).first()
    if row:
        return str(row[0])

    cid = str(uuid.uuid4())
    db.execute(
        text(
            """INSERT INTO clientes (id, numero_documento, nombres, apellidos,
                   telefono, tipo_negocio, nombre_negocio, es_prospecto)
               VALUES (:id,:doc,:nom,:ape,:tel,:tn,:nn,TRUE)"""
        ),
        {
            "id": cid,
            "doc": d_clean["numero_documento"],
            "nom": d_clean.get("nombres", ""),
            "ape": d_clean.get("apellidos", ""),
            "tel": d_clean.get("telefono"),
            "tn": d_clean.get("tipo_negocio", "Comercio Pyme"),
            "nn": d_clean.get("nombre_negocio"),
        },
    )
    return cid


def crear(db: Session, asesor_id: str, agencia_id: str | None, d: dict) -> dict:
    """Crea una solicitud de credito (M5 / HU-17)."""
    d_clean = _normalizar_dropdowns(d)

    cliente_id = _upsert_cliente(db, d_clean)
    sol_id = str(uuid.uuid4())
    expediente = "EXP-" + sol_id.replace("-", "")[:8].upper()

    db.execute(
        text(
            """INSERT INTO solicitudes_credito
                 (id, numero_expediente, asesor_id, cliente_id, agencia_id,
                  canal, tipo_negocio, nombre_negocio, ingresos_estimados,
                  monto_solicitado, plazo_meses, moneda, tipo_cuota, garantia,
                  destino_credito, cuota_estimada, tea_referencial,
                  firma_cliente_base64, estado)
               VALUES
                 (:id,:exp,:asesor,:cli,:ag,'asesor',:tn,:nn,:ing,
                  :monto,:plazo,:mon,:tc,:gar,:dest,:cuota,:tea,:firma,'enviado')"""
        ),
        {
            "id": sol_id,
            "exp": expediente,
            "asesor": asesor_id,
            "cli": cliente_id,
            "ag": agencia_id,
            "tn": d_clean.get("tipo_negocio", "Comercio Pyme"),
            "nn": d_clean.get("nombre_negocio"),
            "ing": d_clean.get("ingresos_estimados"),
            "monto": d_clean["monto_solicitado"],
            "plazo": d_clean["plazo_meses"],
            "mon": d_clean.get("moneda", "PEN"),
            "tc": d_clean.get("tipo_cuota", "mensual"),
            "gar": d_clean.get("garantia", "sin_garantia"),
            "dest": d_clean.get("destino_credito"),
            "cuota": d_clean.get("cuota_estimada"),
            "tea": d_clean.get("tea_referencial"),
            "firma": d_clean.get("firma_cliente_base64"),
        },
    )

    # Payload para el outbox
    payload = {
        "numero_documento": d_clean["numero_documento"],
        "nombres": d_clean.get("nombres", ""),
        "apellidos": d_clean.get("apellidos", ""),
        "monto_solicitado": float(d_clean["monto_solicitado"]),
        "plazo_meses": int(d_clean["plazo_meses"]),
        "numero_expediente": expediente,
        "tipo_negocio": d_clean.get("tipo_negocio", "Comercio Pyme")
    }
    db.execute(
        text(
            """INSERT INTO sync_outbox (id, entidad, entidad_id, operacion, payload, estado)
               VALUES (:id, 'solicitudes_credito', :eid, 'create', CAST(:payload AS jsonb), 'pendiente')"""
        ),
        {
            "id": str(uuid.uuid4()),
            "eid": sol_id,
            "payload": json.dumps(payload),
        },
    )
    db.commit()
    return {"id": sol_id, "numero_expediente": expediente, "estado": "enviado"}


def agregar_nota(db: Session, solicitud_id: str, asesor_id: str, contenido: str) -> dict:
    """Agrega una nota interna a una solicitud (RF-72)."""
    nid = str(uuid.uuid4())
    db.execute(
        text(
            """INSERT INTO solicitudes_notas_internas
                 (id, solicitud_id, asesor_id, contenido)
               VALUES (:id,:sol,:asesor,:cont)"""
        ),
        {"id": nid, "sol": solicitud_id, "asesor": asesor_id, "cont": contenido[:500]},
    )
    db.commit()
    return {"id": nid}


def listar_notas(db: Session, solicitud_id: str) -> list[dict]:
    """Notas internas de una solicitud, recientes primero (RF-72)."""
    rows = db.execute(
        text(
            """SELECT contenido, created_at
               FROM solicitudes_notas_internas
               WHERE solicitud_id = :sol
               ORDER BY created_at DESC"""
        ),
        {"sol": solicitud_id},
    ).mappings().all()
    return [
        {
            "contenido": r["contenido"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
        }
        for r in rows
    ]


def listar(db: Session, asesor_id: str) -> list[dict]:
    """Solicitudes del asesor en el mes actual (HU-20), recientes primero."""
    rows = db.execute(
        text(
            """
            SELECT s.id, s.numero_expediente, s.monto_solicitado, s.monto_aprobado,
                   s.estado, s.created_at, s.tipo_negocio, c.nombres, c.apellidos
            FROM solicitudes_credito s
            JOIN clientes c ON c.id = s.cliente_id
            WHERE s.asesor_id = :asesor
              AND date_trunc('month', s.created_at) = date_trunc('month', now())
            ORDER BY s.created_at DESC
            """
        ),
        {"asesor": asesor_id},
    ).mappings().all()

    lista_solicitudes = []
    for r in rows:
        raw_item = {
            "id": str(r["id"]),
            "numero_expediente": r["numero_expediente"],
            "cliente_nombre": f"{r['nombres']} {r['apellidos']}",
            "monto_solicitado": float(r["monto_solicitado"] or 0),
            "monto_aprobado": float(r["monto_aprobado"] or 0),
            "estado": r["estado"],
            "tipo_negocio": r["tipo_negocio"],
            "created_at": r["created_at"].isoformat() if r["created_at"] else None,
        }
        lista_solicitudes.append(_normalizar_dropdowns(raw_item))

    return lista_solicitudes