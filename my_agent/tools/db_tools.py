import os
from pathlib import Path
from typing import Dict, Optional

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from ..settings import DEFAULT_CLASSIFIED_OUTPUT

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def _get_sql_engine():
    host = os.getenv("MYSQL_HOST", "localhost")
    port = os.getenv("MYSQL_PORT", "3306")
    user = os.getenv("MYSQL_USER")
    password = os.getenv("MYSQL_PASSWORD")
    database = os.getenv("MYSQL_DATABASE")

    if not all([user, password, database]):
        raise ValueError("Variables MYSQL_USER, MYSQL_PASSWORD y MYSQL_DATABASE son requeridas.")

    url = f"mysql+pymysql://{user}:{password}@{host}:{port}/{database}"
    return create_engine(url, pool_pre_ping=True)


def probar_conexion_mysql() -> Dict[str, object]:
    """Verifica la conexion a la base de datos MySQL."""
    engine = _get_sql_engine()
    with engine.connect() as conn:
        version = conn.execute(text("SELECT VERSION()")).scalar()
        conn.execute(text("SELECT 1"))
    return {
        "status": "ok",
        "version": version,
    }


def listar_tablas_mysql(schema: Optional[str] = None) -> Dict[str, object]:
    """Obtiene el listado de tablas disponibles en la base de datos."""
    engine = _get_sql_engine()
    database = schema or os.getenv("MYSQL_DATABASE")
    if not database:
        raise ValueError("Es necesario especificar el esquema o definir MYSQL_DATABASE en el entorno.")

    with engine.connect() as conn:
        resultado = conn.execute(text("SHOW TABLES"))
        tablas = [fila[0] for fila in resultado.fetchall()]

    return {
        "database": database,
        "tablas": tablas,
        "total": len(tablas),
    }


def cargar_resenas_mysql(
    input_file: Optional[str] = None,
    table_name: str = "comentarios_clasificados",
    if_exists: str = "replace",
) -> Dict[str, object]:
    """Carga los datos clasificados a una tabla MySQL."""
    origen = DEFAULT_CLASSIFIED_OUTPUT if input_file is None else DEFAULT_CLASSIFIED_OUTPUT.parent / input_file
    if not origen.exists():
        raise FileNotFoundError(f"No se encontro el archivo: {origen}")

    if origen.suffix.lower() == ".csv":
        df = pd.read_csv(origen)
    else:
        df = pd.read_excel(origen)

    engine = _get_sql_engine()
    with engine.begin() as conn:
        df.to_sql(table_name, conn, if_exists=if_exists, index=False)

    return {
        "tabla": table_name,
        "filas_cargadas": int(len(df)),
        "fuente": str(origen),
    }


def consultar_resenas(
    table_name: str = "comentarios_clasificados",
    limit: int = 20,
    clasificacion_negativa: Optional[str] = None,
    clasificacion_positiva: Optional[str] = None,
    country: Optional[str] = None,
    min_score: Optional[float] = None,
    max_score: Optional[float] = None,
    stay_type: Optional[str] = None,
    stay_room: Optional[str] = None,
    search_text: Optional[str] = None,
    search_in: str = "positive",
    raw_where: Optional[str] = None,
    order_by: Optional[str] = None,
) -> Dict[str, object]:
    """Consulta la base de datos aplicando filtros comunes."""
    engine = _get_sql_engine()
    safe_limit = max(1, min(limit, 200))

    allowed_columns = {
        "name",
        "country",
        "stay_room",
        "stay_nights",
        "stay_date",
        "stay_type",
        "review_date",
        "title",
        "score",
        "positive",
        "negative",
        "clasificacion_negativa",
        "clasificacion_positiva",
    }

    params: Dict[str, object] = {"limit": safe_limit}

    if raw_where:
        where_clause = raw_where.strip()
    else:
        filters = []

        if clasificacion_negativa:
            filters.append("clasificacion_negativa = :negativa")
            params["negativa"] = clasificacion_negativa

        if clasificacion_positiva:
            filters.append("clasificacion_positiva = :positiva")
            params["positiva"] = clasificacion_positiva

        if country:
            filters.append("country = :country")
            params["country"] = country

        if stay_type:
            filters.append("stay_type = :stay_type")
            params["stay_type"] = stay_type

        if stay_room:
            filters.append("stay_room = :stay_room")
            params["stay_room"] = stay_room

        if min_score is not None:
            filters.append("CAST(score AS DECIMAL(10,2)) >= :min_score")
            params["min_score"] = float(min_score)

        if max_score is not None:
            filters.append("CAST(score AS DECIMAL(10,2)) <= :max_score")
            params["max_score"] = float(max_score)

        if search_text:
            column = search_in.lower()
            if column not in {"positive", "negative", "title"}:
                column = "positive"
            filters.append(f"{column} LIKE :search")
            params["search"] = f"%{search_text}%"

        if filters:
            where_clause = "WHERE " + " AND ".join(filters)
        else:
            where_clause = ""

    order_clause = ""
    if order_by:
        parts = order_by.split()
        column = parts[0]
        direction = parts[1].upper() if len(parts) > 1 else "ASC"
        if column in allowed_columns and direction in {"ASC", "DESC"}:
            order_clause = f" ORDER BY {column} {direction}"

    sql = text(f"SELECT * FROM {table_name} {where_clause}{order_clause} LIMIT :limit")

    with engine.connect() as conn:
        result = conn.execute(sql, params)
        columns = result.keys()
        rows = [dict(zip(columns, row)) for row in result.fetchall()]

    return {
        "filas": rows,
        "total_devueltas": len(rows),
        "limit_aplicado": safe_limit,
        "consulta": f"SELECT * FROM {table_name} {where_clause}{order_clause} LIMIT {safe_limit}",
    }


def interpretar_consulta(
    mensaje: str,
    table_name: str = "comentarios_clasificados",
) -> Dict[str, object]:
    """Interpreta una consulta en lenguaje natural y delega en `consultar_resenas`."""
    texto = mensaje.lower()
    limite = 20

    for palabra in texto.split():
        if palabra.isdigit():
            limite = int(palabra)
            break

    campos = {
        "clasificacion_negativa": None,
        "clasificacion_positiva": None,
        "country": None,
        "stay_type": None,
        "stay_room": None,
    }

    mapping_neg = {
        "urgente": "urgente",
        "grave": "grave",
        "negativo": "grave",
        "negativos": "grave",
        "normal": "normal",
    }
    mapping_pos = {
        "memorable": "memorable",
        "interesante": "interesante",
        "positiva": "interesante",
        "positivas": "interesante",
        "normal": "normal",
    }

    for palabra, valor in mapping_neg.items():
        if palabra in texto:
            campos["clasificacion_negativa"] = valor
            break

    for palabra, valor in mapping_pos.items():
        if palabra in texto:
            campos["clasificacion_positiva"] = valor
            break

    if "habitacion" in texto:
        campos["stay_room"] = "habitacion"

    for palabra in ("familia", "pareja", "negocios", "viaje"):
        if palabra in texto:
            campos["stay_type"] = palabra

    for palabra in texto.split():
        if len(palabra) == 2 and palabra.isalpha():
            campos["country"] = palabra.upper()

    if "positivo" in texto or "positivos" in texto:
        search_in = "positive"
    elif "negativo" in texto or "negativos" in texto:
        search_in = "negative"
    else:
        search_in = "positive"

    if "score" in texto or "puntuacion" in texto:
        order_by = "score DESC"
    elif "reciente" in texto:
        order_by = "review_date DESC"
    else:
        order_by = None

    resultado = consultar_resenas(
        table_name=table_name,
        limit=limite,
        clasificacion_negativa=campos["clasificacion_negativa"],
        clasificacion_positiva=campos["clasificacion_positiva"],
        country=campos["country"],
        stay_type=campos["stay_type"],
        stay_room=campos["stay_room"],
        search_in=search_in,
        order_by=order_by,
    )
    resultado["interpretacion"] = {
        "limite": limite,
        "clasificacion_negativa": campos["clasificacion_negativa"],
        "clasificacion_positiva": campos["clasificacion_positiva"],
        "country": campos["country"],
        "stay_type": campos["stay_type"],
        "stay_room": campos["stay_room"],
        "search_in": search_in,
        "order_by": order_by,
    }
    return resultado


def etl_resenas(
    source_table: str = "comentarios_clasificados",
    dest_table: str = "resenas_etl",
    export_file: Optional[str] = None,
) -> Dict[str, object]:
    """Realiza un proceso ETL simple y genera una tabla resumen."""
    engine = _get_sql_engine()

    with engine.connect() as conn:
        df = pd.read_sql(text(f"SELECT * FROM {source_table}"), conn)

    if df.empty:
        return {
            "mensaje": f"La tabla {source_table} no contiene datos.",
            "tabla_destino": dest_table,
        }

    df["score_num"] = pd.to_numeric(df.get("score"), errors="coerce")
    df["score_band"] = pd.cut(
        df["score_num"],
        bins=[-1, 6.5, 8.0, 10.1],
        labels=["bajo", "medio", "alto"],
    )

    resumen = (
        df.groupby(
            [
                df.get("clasificacion_negativa", pd.Series(dtype=str)).fillna("sin_clasificacion"),
                df.get("clasificacion_positiva", pd.Series(dtype=str)).fillna("sin_clasificacion"),
                df["score_band"].fillna("sin_dato"),
            ]
        )
        .size()
        .reset_index(name="total")
    )

    with engine.begin() as conn:
        resumen.to_sql(dest_table, conn, if_exists="replace", index=False)

    destino = None
    if export_file:
        destino = DEFAULT_CLASSIFIED_OUTPUT.parent / export_file
        if destino.suffix.lower() == ".csv":
            resumen.to_csv(destino, index=False)
        else:
            resumen.to_excel(destino, index=False)

    return {
        "tabla_origen": source_table,
        "tabla_destino": dest_table,
        "filas_origen": int(len(df)),
        "filas_resumen": int(len(resumen)),
        "archivo_exportado": str(destino) if destino else None,
    }
