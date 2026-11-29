"""
Dashboard del monitor de coyuntura (Hito 3). Reemplaza al monitor de Power BI.

Lee TODO desde la base SQL del proyecto:
  - vista_mensual y vista_imacec  (sql/04_vistas_analisis.sql)
  - proyeccion_imacec y pronosticos_oos (tablas que escribe el notebook 02)

y guarda una figura compuesta en dashboard/dashboard_imacec.png, que se usa en
la presentación. Se regenera sin pasos manuales:

    python src/dashboard.py

(antes debe haberse ejecutado notebooks/02_modelos_y_pronostico.ipynb, que
estima los modelos y guarda la proyección en la base)
"""
from __future__ import annotations

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.gridspec import GridSpec
from sqlalchemy import text
from statsmodels.tsa.seasonal import STL

try:
    import config
    import datos
except ImportError:
    from src import config, datos  # type: ignore

ROJO, AMARILLO, VERDE, GRIS = "#d62728", "#f2b701", "#2ca02c", "#9e9e9e"
COLOR_UDP = "#800020"


# ------------------------------------------------------------
# Reglas del semáforo
# ------------------------------------------------------------
# Cada indicador se colorea según lo que significa para la ACTIVIDAD:
# verde = favorable, amarillo = neutral o en vigilancia, rojo = desfavorable.
# Los umbrales son simples y explicables: rango meta del BCCh para la
# inflación, 50 puntos (neutral) para el IMCE, la historia 2011-2019 para la
# incertidumbre y la dirección del cambio en 12 meses para el resto.
def color_semaforo(nombre: str, valor: float, cambio_12m: float, historia: pd.Series) -> str:
    if nombre == "IMACEC a/a (%)":
        return VERDE if valor >= 2 else (AMARILLO if valor >= 0 else ROJO)
    if nombre == "Inflación 12m (%)":
        return VERDE if 2 <= valor <= 4 else (AMARILLO if valor <= 5 else ROJO)
    if nombre == "Desempleo (%)":
        return VERDE if cambio_12m < 0 else (AMARILLO if cambio_12m <= 0.5 else ROJO)
    if nombre == "IMCE (50 = neutral)":
        return VERDE if valor > 52 else (AMARILLO if valor >= 48 else ROJO)
    if nombre == "TPM (%)":
        return VERDE if cambio_12m < 0 else (AMARILLO if cambio_12m == 0 else ROJO)
    if nombre == "Cobre (USD/lb)":
        return VERDE if cambio_12m > 0 else ROJO
    if nombre in ("Brent (USD/barril)", "Dólar (CLP/USD)"):
        # Alzas fuertes encarecen costos e importaciones
        cambio_pct = 100 * cambio_12m / (valor - cambio_12m)
        return VERDE if cambio_pct < 0 else (AMARILLO if cambio_pct <= 10 else ROJO)
    if nombre == "Incertidumbre (EPU)":
        # La EPU no tiene un nivel "neutral": se compara con su propia historia 2011-2019
        mediana, p75 = historia.loc["2011":"2019"].quantile([0.5, 0.75])
        return VERDE if valor <= mediana else (AMARILLO if valor <= p75 else ROJO)
    return GRIS


def construir_semaforo(panel: pd.DataFrame, aa: pd.Series) -> pd.DataFrame:
    """Último dato de cada indicador, su cambio en 12 meses y el color del semáforo."""
    indicadores = {
        "IMACEC a/a (%)": aa,
        "Inflación 12m (%)": panel["inflacion_12m"],
        "Desempleo (%)": panel["desempleo"],
        "IMCE (50 = neutral)": panel["imce"],
        "TPM (%)": panel["tpm"],
        "Cobre (USD/lb)": panel["cobre"],
        "Brent (USD/barril)": panel["brent"],
        "Dólar (CLP/USD)": panel["dolar"],
        "Incertidumbre (EPU)": panel["epu"],
    }
    filas = []
    for nombre, serie in indicadores.items():
        serie = serie.dropna()
        fecha = serie.index[-1]
        valor = serie.iloc[-1]
        cambio = valor - serie.loc[fecha - pd.DateOffset(months=12)]
        filas.append({"Indicador": nombre, "Mes": fecha, "Valor": valor, "Cambio 12m": cambio,
                      "Color": color_semaforo(nombre, valor, cambio, serie)})
    return pd.DataFrame(filas)


def main() -> None:
    engine = datos.obtener_engine()
    datos.crear_vistas(engine)
    panel = datos.cargar_panel(engine)
    imacec = datos.cargar_imacec(engine)
    proyeccion = pd.read_sql(text("SELECT * FROM proyeccion_imacec"), engine, parse_dates=["mes"], index_col="mes")
    oos = pd.read_sql(text("SELECT * FROM pronosticos_oos"), engine, parse_dates=["mes"], index_col="mes")

    aa = imacec["var_interanual_pct"].dropna()
    pm3 = imacec["var_interanual_pm3"].dropna()
    ultimo = aa.index[-1]

    # Indicador derivado: IMACEC desestacionalizado con STL (en log, patrón multiplicativo)
    log_imacec = np.log(imacec["valor"].dropna())
    imacec_sa = np.exp(log_imacec - STL(log_imacec, period=12, seasonal=13, robust=True).fit().seasonal)

    fig = plt.figure(figsize=(16, 9))
    gs = GridSpec(2, 3, figure=fig, height_ratios=[1.15, 1], width_ratios=[1.25, 1.25, 1], hspace=0.45, wspace=0.42)
    prom_proy = proyeccion["aa_sarima"].mean()
    fig.suptitle(f"Monitor de coyuntura IMACEC · la actividad está estancada ({aa.iloc[-1]:+.1f}% a/a en {ultimo:%m-%Y}) "
                 f"y proyectamos una recuperación lenta ({prom_proy:+.1f}% promedio en 12 meses)",
                 fontsize=13.5, fontweight="bold", x=0.5, y=0.985)

    # Panel 1: historia, último dato, proyección e intervalos, benchmark ingenuo
    ax1 = fig.add_subplot(gs[0, :2])
    hist = aa.loc["2022":]
    ax1.bar(hist.index, hist, width=22, color=[VERDE if v >= 0 else ROJO for v in hist], alpha=0.35, label="IMACEC a/a observado")
    ax1.plot(pm3.loc["2022":].index, pm3.loc["2022":], color="black", lw=1.6, label="Promedio móvil 3 meses (SQL)")
    ax1.fill_between(proyeccion.index, proyeccion["aa_inf95"], proyeccion["aa_sup95"], color=COLOR_UDP, alpha=0.10, label="IC 95%")
    ax1.fill_between(proyeccion.index, proyeccion["aa_inf80"], proyeccion["aa_sup80"], color=COLOR_UDP, alpha=0.20, label="IC 80%")
    ax1.plot(proyeccion.index, proyeccion["aa_sarima"], color=COLOR_UDP, lw=2.4, marker="o", ms=3.5, label="Proyección SARIMA")
    ax1.plot(proyeccion.index, proyeccion["aa_ingenuo"], color="#555555", ls=":", lw=2, label="Benchmark ingenuo")
    ax1.scatter([ultimo], [aa.iloc[-1]], s=110, color=COLOR_UDP, edgecolor="black", zorder=6)
    ax1.annotate(f"Último dato\n{ultimo:%b-%Y}: {aa.iloc[-1]:+.2f}%", (ultimo, aa.iloc[-1]), xytext=(-150, -55),
                 textcoords="offset points", fontsize=9.5, fontweight="bold", arrowprops=dict(arrowstyle="->"))
    ax1.axhline(0, color="black", lw=0.8)
    ax1.axvline(ultimo, color="gray", ls="--", lw=1)
    ax1.set_ylim(-10, 15)
    ax1.set_title("IMACEC: variación interanual (%), historia y proyección a 12 meses", fontweight="bold", fontsize=11)
    ax1.legend(ncol=3, fontsize=8.5, loc="upper left")
    ax1.grid(alpha=0.3)

    # Panel 2: semáforo
    ax2 = fig.add_subplot(gs[0, 2])
    ax2.axis("off")
    semaforo = construir_semaforo(panel, aa)
    ax2.set_title("Semáforo de coyuntura", fontweight="bold", fontsize=11, pad=22)
    for i, fila in semaforo.iterrows():
        y = 0.93 - i * 0.105
        ax2.add_patch(plt.Circle((0.04, y), 0.028, color=fila["Color"], transform=ax2.transAxes, clip_on=False))
        ax2.text(0.10, y, fila["Indicador"], va="center", fontsize=9.6, transform=ax2.transAxes)
        ax2.text(0.82, y, f"{fila['Valor']:,.1f}", va="center", ha="right", fontsize=9.6, fontweight="bold", transform=ax2.transAxes)
        ax2.text(1.05, y, f"{fila['Cambio 12m']:+,.1f}", va="center", ha="right", fontsize=9, color="#444444", transform=ax2.transAxes)
    ax2.text(0.82, 1.01, "Último", ha="right", fontsize=8.5, color="#444444", transform=ax2.transAxes)
    ax2.text(1.05, 1.01, "Δ 12m", ha="right", fontsize=8.5, color="#444444", transform=ax2.transAxes)

    # Panel 3: indicador derivado, IMACEC desestacionalizado
    ax3 = fig.add_subplot(gs[1, 0])
    ax3.plot(imacec["valor"].loc["2023":], color=GRIS, lw=1, marker="o", ms=2.5, label="Original")
    ax3.plot(imacec_sa.loc["2023":], color=VERDE, lw=2.4, label="Desestacionalizado (STL)")
    ax3.set_title("IMACEC desestacionalizado (índice)", fontweight="bold", fontsize=11)
    ax3.legend(fontsize=8.5)
    ax3.grid(alpha=0.3)

    # Panel 4: componentes minero y no minero
    ax4 = fig.add_subplot(gs[1, 1])
    comp = pd.read_sql(text("SELECT nombre, mes, var_interanual_pct FROM vista_imacec WHERE mes >= '2024-01-01'"),
                       engine, parse_dates=["mes"]).pivot(index="mes", columns="nombre", values="var_interanual_pct")
    ax4.plot(comp["IMACEC Minero"], color="#ff7f0e", lw=1.6, label="Minero")
    ax4.plot(comp["IMACEC No Minero"], color="#1f77b4", lw=2, label="No minero")
    ax4.axhline(0, color="black", lw=0.8)
    ax4.set_title("La caída viene de la minería (a/a, %)", fontweight="bold", fontsize=11)
    ax4.legend(fontsize=8.5)
    ax4.grid(alpha=0.3)

    # Panel 5: evaluación fuera de muestra (mismos 93 meses para todos)
    ax5 = fig.add_subplot(gs[1, 2])
    modelos = ["Ingenuo", "SARIMA", "AR(p)", "Lasso", "Random Forest"]
    rmse = pd.Series({m: np.sqrt(((oos["Observado"] - oos[m]) ** 2).mean()) for m in modelos}).sort_values()
    colores = [COLOR_UDP if m == "SARIMA" else ("#555555" if m == "Ingenuo" else "#9ecae1") for m in rmse.index]
    ax5.barh(rmse.index[::-1], rmse.values[::-1], color=colores[::-1])
    for i, v in enumerate(rmse.values[::-1]):
        ax5.text(v + 0.05, i, f"{v:.2f}", va="center", fontsize=9)
    ax5.set_xlim(0, rmse.max() * 1.2)
    ax5.set_title(f"Error un mes adelante (RMSE, pp)\n{oos.index[0]:%Y}-{oos.index[-1]:%Y}, mismos meses", fontweight="bold", fontsize=11)
    ax5.grid(alpha=0.3, axis="x")

    for ax in (ax3, ax4):
        ax.xaxis.set_major_locator(mdates.YearLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.text(0.01, 0.005, f"Fuente: Banco Central de Chile (API BDE), base SQL del proyecto con corte al 31-10-2026. "
             f"Proyección: SARIMA(2,1,0)x(0,1,1)12 sobre el log del IMACEC. Ejercicio académico, no es un pronóstico oficial.",
             fontsize=8, color="#555555")

    salida = config.RAIZ / "dashboard" / "dashboard_imacec.png"
    fig.savefig(salida, dpi=150, bbox_inches="tight")
    print(f"[OK] Dashboard guardado en {salida}")


if __name__ == "__main__":
    main()
