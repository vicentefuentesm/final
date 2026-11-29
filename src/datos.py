"""
Lectura de datos para el análisis, los modelos y el dashboard (Hito 3).

Todo el análisis parte de la base SQL del proyecto (data/coyuntura.db):
primero se crean las vistas de sql/04_vistas_analisis.sql y luego se leen
con pandas. Así el notebook y el dashboard usan exactamente los mismos datos.

Uso:
    from datos import obtener_engine, crear_vistas, cargar_panel, cargar_imacec
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

try:
    import config
except ImportError:
    from src import config  # type: ignore

# Nombres cortos para trabajar en Python (columna -> nombre en la base)
NOMBRES_CORTOS = {
    "IMACEC Total": "imacec",
    "IMACEC Minero": "imacec_minero",
    "IMACEC No Minero": "imacec_no_minero",
    "EPU Chile": "epu",
    "Tasa de Politica Monetaria": "tpm",
    "IPC general historico, variacion mensual": "ipc_mm",
    "Tasa de desocupacion total ajustada estacionalmente": "desempleo",
    "Precio cobre refinado BML": "cobre",
    "Precio petroleo Brent": "brent",
    "Tipo de cambio nominal dolar observado": "dolar",
    "Indice de actividad del comercio al por menor": "comercio",
    "IMCE Total": "imce",
}


def obtener_engine():
    """Conexión a la base SQLite del proyecto."""
    return create_engine(f"sqlite:///{config.RUTA_DB}")


def crear_vistas(engine) -> None:
    """Ejecuta sql/04_vistas_analisis.sql (borra y vuelve a crear las vistas)."""
    script = (config.RUTA_SQL / "04_vistas_analisis.sql").read_text(encoding="utf-8")
    with engine.begin() as conn:
        for sentencia in script.split(";"):
            # Saltar los bloques que solo tienen comentarios
            lineas = [l for l in sentencia.splitlines() if l.strip() and not l.strip().startswith("--")]
            if lineas:
                conn.execute(text(sentencia))


def cargar_panel(engine) -> pd.DataFrame:
    """Panel mensual en formato ancho: una columna por serie, una fila por mes."""
    largo = pd.read_sql(text("SELECT nombre, mes, valor FROM vista_mensual"), engine, parse_dates=["mes"])
    ancho = largo.pivot(index="mes", columns="nombre", values="valor").rename(columns=NOMBRES_CORTOS)
    ancho = ancho.rename_axis(columns=None).asfreq("MS")

    # Inflación de 12 meses a partir de la variación mensual del IPC:
    # se acumulan los 12 últimos meses (producto de los factores 1 + v/100).
    factor = np.log1p(ancho["ipc_mm"] / 100)
    ancho["inflacion_12m"] = 100 * (np.exp(factor.rolling(12).sum()) - 1)
    return ancho


def cargar_imacec(engine) -> pd.DataFrame:
    """IMACEC Total con sus variaciones calculadas en SQL (funciones de ventana)."""
    consulta = text("""
        SELECT mes, valor, var_mensual_pct, var_interanual_pct, var_interanual_pm3
        FROM vista_imacec
        WHERE nombre = 'IMACEC Total'
        ORDER BY mes
    """)
    return pd.read_sql(consulta, engine, parse_dates=["mes"], index_col="mes").asfreq("MS")
