from collections import Counter
from typing import Dict, Optional

import pandas as pd

from ..settings import DEFAULT_CLASSIFIED_OUTPUT, DEFAULT_SCRAPE_DIR, DEFAULT_SCRAPE_OUTPUT


def _clasificacion_negativa(texto: str) -> str:
    if not texto or texto.lower() in {"nan", "none"}:
        return "normal"
    texto_limpio = texto.lower()
    urgente = [
        "peligro",
        "fatal",
        "terrible",
        "asquer",
        "sucio",
        "insalubre",
        "plaga",
        "nunca volver",
        "insegur",
        "horrible",
        "robo",
        "sin agua",
        "sin luz",
        "insoportable",
        "emergencia",
    ]
    grave = [
        "muy mal",
        "mala",
        "malo",
        "deficiente",
        "problema",
        "averia",
        "ruido",
        "demora",
        "olia",
        "falta",
        "no habia",
        "tarde",
    ]
    if any(token in texto_limpio for token in urgente):
        return "urgente"
    if any(token in texto_limpio for token in grave):
        return "grave"
    return "normal"


def _clasificacion_positiva(texto: str) -> str:
    if not texto or texto.lower() in {"nan", "none"}:
        return "normal"
    texto_limpio = texto.lower()
    memorable = [
        "inolvidable",
        "excepcional",
        "maravillos",
        "espectacular",
        "perfect",
        "fantastic",
        "increible",
        "insuperable",
        "magnific",
    ]
    interesante = [
        "agrad",
        "bonit",
        "limpio",
        "bueno",
        "bien",
        "genial",
        "recomen",
        "comodo",
        "confort",
    ]
    if any(token in texto_limpio for token in memorable):
        return "memorable"
    if any(token in texto_limpio for token in interesante):
        return "interesante"
    return "normal"


def clasificar_resenas(
    input_file: Optional[str] = None,
    output_file: Optional[str] = None,
) -> Dict[str, object]:
    """Clasifica resenas positivas y negativas segun su impacto."""
    origen = DEFAULT_SCRAPE_OUTPUT if input_file is None else (DEFAULT_SCRAPE_DIR / input_file)
    if not origen.exists():
        raise FileNotFoundError(f"No se encontro el archivo de entrada: {origen}")

    if origen.suffix.lower() == ".csv":
        df = pd.read_csv(origen)
    else:
        df = pd.read_excel(origen)

    positivo_col = None
    negativo_col = None
    for column in df.columns:
        nombre = column.lower()
        if positivo_col is None and ("positivo" in nombre or "positive" in nombre):
            positivo_col = column
        if negativo_col is None and ("negativo" in nombre or "negative" in nombre):
            negativo_col = column

    if negativo_col is None:
        df["clasificacion_negativa"] = "normal"
    else:
        df["clasificacion_negativa"] = df[negativo_col].astype(str).apply(_clasificacion_negativa)

    if positivo_col is None:
        df["clasificacion_positiva"] = "normal"
    else:
        df["clasificacion_positiva"] = df[positivo_col].astype(str).apply(_clasificacion_positiva)

    destino = DEFAULT_CLASSIFIED_OUTPUT if output_file is None else (DEFAULT_SCRAPE_DIR / output_file)
    if destino.suffix.lower() == ".csv":
        df.to_csv(destino, index=False)
    else:
        df.to_excel(destino, index=False)

    resumen_neg = Counter(df["clasificacion_negativa"])
    resumen_pos = Counter(df["clasificacion_positiva"])

    return {
        "archivo": str(destino),
        "total_registros": int(len(df)),
        "negativos": dict(resumen_neg),
        "positivos": dict(resumen_pos),
    }


def leer_resumen_resenas(
    input_file: Optional[str] = None,
    limite: int = 5,
) -> Dict[str, object]:
    """Devuelve un resumen del archivo de resenas con ejemplos."""
    if input_file is not None:
        origen = DEFAULT_SCRAPE_DIR / input_file
    elif DEFAULT_CLASSIFIED_OUTPUT.exists():
        origen = DEFAULT_CLASSIFIED_OUTPUT
    else:
        origen = DEFAULT_SCRAPE_OUTPUT

    if not origen.exists():
        raise FileNotFoundError(f"No se encontro el archivo: {origen}")

    if origen.suffix.lower() == ".csv":
        df = pd.read_csv(origen)
    else:
        df = pd.read_excel(origen)

    filas = min(max(limite, 1), len(df))
    ejemplos = df.head(filas).to_dict(orient="records")

    resumen: Dict[str, Dict[str, int]] = {}
    if "clasificacion_negativa" in df.columns:
        resumen["negativos"] = dict(Counter(df["clasificacion_negativa"]))
    if "clasificacion_positiva" in df.columns:
        resumen["positivos"] = dict(Counter(df["clasificacion_positiva"]))

    return {
        "archivo": str(origen),
        "total_registros": int(len(df)),
        "ejemplos": ejemplos,
        "resumen": resumen,
    }
