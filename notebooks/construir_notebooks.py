"""
Genera los notebooks del Hito 3 a partir de este script (para mantener el
código ordenado y versionable). Luego se ejecutan con:

    jupyter nbconvert --to notebook --execute --inplace notebooks/01_coyuntura_y_relaciones.ipynb
    jupyter nbconvert --to notebook --execute --inplace notebooks/02_modelos_y_pronostico.ipynb
"""
from pathlib import Path

import nbformat as nbf

AQUI = Path(__file__).parent

ENCABEZADO = r"""
|<img src="https://www.udp.cl/cms/wp-content/uploads/2021/06/UDP_LogoRGB_2lineas_Color_SinFondo.png" width="450" height="90">| <p><b>Ciencia de Datos para la Economía (ICO09425)</b></p><p><b>Escuela de Ingeniería Comercial - Universidad Diego Portales</b></p><p><b>Profesor:</b> Luis Cuevas Parra</p><p><b>Integrantes:</b> Matías Pinto, Matías Araya, Vicente Fuentes Martínez e Ignacio Montero</p>|
|---|---|
"""

PREPARACION = r"""
import os
import sys
import warnings
from pathlib import Path

# Los procesos en paralelo del Random Forest no heredan los filtros de avisos: se los pasamos por el entorno
os.environ["PYTHONWARNINGS"] = "ignore"

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Las funciones del proyecto están en src/ (lectura de la base SQL)
sys.path.append("../src")
import datos

warnings.filterwarnings("ignore")   # oculta avisos técnicos de statsmodels que no cambian los resultados
plt.rcParams.update({"figure.dpi": 110, "font.size": 10.5, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False})

# Carpetas donde se guardan las figuras y los resultados que usan el informe y el dashboard
FIGURAS = Path("../reports/figuras"); FIGURAS.mkdir(parents=True, exist_ok=True)
RESULTADOS = Path("../reports/resultados"); RESULTADOS.mkdir(parents=True, exist_ok=True)

# Paleta del proyecto (la misma del curso)
COLOR_UDP, COLOR_TREND, COLOR_OK = "#800020", "#1f77b4", "#2ca02c"
COLOR_ALERT, COLOR_ALT, COLOR_GRAY = "#d62728", "#ff7f0e", "#7f7f7f"
"""


def construir(nombre, celdas):
    nb = nbf.v4.new_notebook()
    nb["cells"] = [nbf.v4.new_markdown_cell(t.strip("\n")) if tipo == "md" else nbf.v4.new_code_cell(t.strip("\n"))
                   for tipo, t in celdas]
    nb["metadata"] = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                      "language_info": {"name": "python"}}
    nbf.write(nb, AQUI / nombre)
    print("escrito:", nombre, len(celdas), "celdas")


# =====================================================================================
# NOTEBOOK 1: COYUNTURA Y RELACIONES
# =====================================================================================
c1 = []
md = lambda t: c1.append(("md", t))
code = lambda t: c1.append(("code", t))

md(ENCABEZADO)
md(r"""
# Hito 3 · Notebook 1: Diagnóstico de coyuntura y relaciones del IMACEC

**Pregunta de investigación:** ¿Cuál es nuestra proyección para la variación interanual del IMACEC durante los próximos 12 meses, en qué evidencia y modelos se sustenta, y cuáles son los principales riesgos del escenario?

En este notebook respondemos la primera parte: **qué está pasando hoy con la actividad** y **qué variables se mueven con ella**. El notebook 2 estima los modelos y entrega la proyección.

| Sección | Contenido |
|---|---|
| 1 | Datos: lectura desde la base SQL (vistas con JOIN, GROUP BY y funciones de ventana) |
| 2 | El IMACEC hoy: nivel, variación interanual y comparación con su historia |
| 3 | Desestacionalización (STL) y composición minero / no minero |
| 4 | Indicadores de contexto: política monetaria, precios, empleo, expectativas y sector externo |
| 5 | Relaciones: correlaciones y rezagos con la actividad |
| 6 | Estacionariedad de las series que usarán los modelos |
""")
md("## 0. Preparación del entorno")
code(PREPARACION + r"""
from statsmodels.tsa.seasonal import STL
from statsmodels.tsa.stattools import adfuller
""")

md(r"""
## 1. Datos desde la base SQL

Los datos vienen del pipeline del proyecto: `src/carga_db.py` descarga las 12 series desde la API del Banco Central de Chile (fecha de corte **31 de octubre de 2026**) y las guarda en `data/coyuntura.db` (tablas `temas`, `series` y `observaciones`).

Para el análisis creamos dos vistas en `sql/04_vistas_analisis.sql`:

- **`vista_mensual`**: une las tres tablas con **JOIN** y lleva la TPM y el dólar (diarios) a frecuencia mensual con **GROUP BY** y el promedio del mes.
- **`vista_imacec`**: calcula con **funciones de ventana** (`LAG(valor, 12) OVER (PARTITION BY ... ORDER BY mes)`) la variación interanual del IMACEC y de sus componentes, y su promedio móvil de 3 meses.
""")
code(r"""
# Crear las vistas (se borran y se vuelven a crear, así siempre reflejan la base actual)
engine = datos.obtener_engine()
datos.crear_vistas(engine)

# Revisión rápida de la base: cuántos datos tiene cada serie y hasta cuándo (consulta del Hito 2)
revision = pd.read_sql((datos.config.RUTA_SQL / "03_revision_base.sql").read_text(encoding="utf-8"), engine)
display(revision)
""")
code(r"""
# Panel mensual (una columna por serie) e IMACEC con sus variaciones calculadas en SQL
panel = datos.cargar_panel(engine)
imacec = datos.cargar_imacec(engine)

ultimo_mes = imacec["valor"].last_valid_index()
print(f"Último IMACEC disponible: {ultimo_mes:%B %Y}")
display(imacec.tail(6).round(2))
""")

md(r"""
## 2. El IMACEC hoy

Usamos la **variación interanual (a/a)** como variable objetivo: compara cada mes con el mismo mes del año anterior, así el efecto calendario (vacaciones de febrero, fiestas de diciembre) se cancela casi solo (U2-04). La variación mensual sin ajustar no sirve para leer la coyuntura: salta ±10 % solo por el calendario.
""")
code(r"""
aa = imacec["var_interanual_pct"].dropna()
pm3 = imacec["var_interanual_pm3"].dropna()

fig, axes = plt.subplots(2, 1, figsize=(13, 7.5), sharex=True)
axes[0].plot(imacec.index, imacec["valor"], color=COLOR_UDP, lw=1.3)
axes[0].set_title("IMACEC (índice 2018 = 100)", fontweight="bold")

axes[1].bar(aa.index, aa, width=25, color=[COLOR_OK if v >= 0 else COLOR_ALERT for v in aa], alpha=0.6, label="Variación a/a")
axes[1].plot(pm3.index, pm3, color="black", lw=1.6, label="Promedio móvil 3 meses (SQL)")
axes[1].scatter([aa.index[-1]], [aa.iloc[-1]], s=80, color=COLOR_UDP, zorder=5)
axes[1].annotate(f"{aa.index[-1]:%b-%Y}: {aa.iloc[-1]:.1f}%", (aa.index[-1], aa.iloc[-1]),
                 xytext=(-140, 30), textcoords="offset points", arrowprops=dict(arrowstyle="->"))
axes[1].axhline(0, color="black", lw=0.8)
axes[1].set_ylim(-17, 21)
axes[1].set_title("Variación interanual del IMACEC (%)", fontweight="bold")
axes[1].legend(loc="upper left")
plt.tight_layout()
plt.savefig(FIGURAS / "01_imacec_nivel_aa.png", dpi=150, bbox_inches="tight")
plt.show()
""")
code(r"""
# ¿Cómo se compara el presente con la historia?
periodos = {"2011-2019 (antes de la pandemia)": ("2011", "2019"),
            "2020-2021 (pandemia y rebote)": ("2020", "2021"),
            "2022-2024": ("2022", "2024"),
            "2025": ("2025", "2025"),
            "2026 (ene-sep)": ("2026", "2026")}
resumen = pd.DataFrame({nombre: {"Promedio a/a (%)": aa.loc[a:b].mean(),
                                 "Mínimo (%)": aa.loc[a:b].min(),
                                 "Máximo (%)": aa.loc[a:b].max(),
                                 "Meses con a/a negativa": int((aa.loc[a:b] < 0).sum()),
                                 "Meses": int(aa.loc[a:b].count())}
                        for nombre, (a, b) in periodos.items()}).T
display(resumen.round(2))
print("Últimos 9 meses (a/a, %):")
display(aa.loc["2026"].round(2).to_frame("a/a").T)
""")
md(r"""
> **Lectura:** el IMACEC creció en promedio 3,1 % entre 2011 y 2019, pero desde 2022 la actividad avanza bastante más lento (cerca de 1–2 %). En 2026 la variación interanual promedia **−0,5 %**: **siete de los nueve meses del año son negativos** y el dato de septiembre (−0,1 %) muestra una actividad estancada. El promedio móvil de 3 meses calculado en SQL confirma que no es un mes aislado.
""")

md(r"""
## 3. Desestacionalización y composición

### 3.1 IMACEC desestacionalizado (STL)

Para ver el ritmo "en el margen" desestacionalizamos con **STL** (U2-04), con `robust=True` para que la pandemia no contamine el patrón estacional. Trabajamos en logaritmos: el patrón estacional del IMACEC es multiplicativo.
""")
code(r"""
log_imacec = np.log(imacec["valor"].dropna())
stl = STL(log_imacec, period=12, seasonal=13, robust=True).fit()
imacec_sa = np.exp(log_imacec - stl.seasonal)          # serie desestacionalizada (en índice)
mm_sa = 100 * imacec_sa.pct_change()                    # variación mensual desestacionalizada

fig, ax = plt.subplots(figsize=(13, 4.2))
desde = "2022-01"
ax.plot(imacec["valor"].loc[desde:], color=COLOR_GRAY, marker="o", ms=3, lw=1, label="Original")
ax.plot(imacec_sa.loc[desde:], color=COLOR_OK, lw=2.5, label="Desestacionalizado (STL)")
ax.set_title("IMACEC original y desestacionalizado", fontweight="bold")
ax.legend()
plt.tight_layout()
plt.savefig(FIGURAS / "02_imacec_desestacionalizado.png", dpi=150, bbox_inches="tight")
plt.show()

tabla_sa = pd.DataFrame({"m/m original (%)": imacec["var_mensual_pct"], "m/m desestacionalizada (%)": mm_sa}).loc["2025-10":]
tabla_sa.index = tabla_sa.index.strftime("%b-%Y")
display(tabla_sa.round(2).T)
print(f"Cambio del IMACEC desestacionalizado en los últimos 6 meses: {100 * (imacec_sa.iloc[-1] / imacec_sa.iloc[-7] - 1):.2f}%")
""")
md(r"""
> **Lectura:** la serie desestacionalizada muestra un IMACEC **plano o levemente a la baja desde fines de 2025** (−0,45 % en los últimos seis meses), con variaciones mensuales que oscilan alrededor de cero. Septiembre muestra un repunte (+1,1 % desestacionalizado) que todavía hay que confirmar: como advierte U2-04, el último dato desestacionalizado es el más incierto.
""")
md(r"""
### 3.2 Minero y no minero

¿La debilidad viene de la minería o del resto de la economía? Comparamos la variación interanual de ambos componentes (también calculada en SQL).
""")
code(r"""
componentes = pd.read_sql(datos.text("SELECT nombre, mes, var_interanual_pct FROM vista_imacec"), engine, parse_dates=["mes"])
componentes = componentes.pivot(index="mes", columns="nombre", values="var_interanual_pct").loc["2022":]

fig, ax = plt.subplots(figsize=(13, 4.2))
ax.plot(componentes["IMACEC Minero"], color=COLOR_ALT, lw=1.5, label="Minero")
ax.plot(componentes["IMACEC No Minero"], color=COLOR_TREND, lw=2, label="No minero")
ax.plot(componentes["IMACEC Total"], color="black", lw=1.2, ls="--", label="Total")
ax.axhline(0, color="black", lw=0.8)
ax.set_title("Variación interanual del IMACEC por componente (%)", fontweight="bold")
ax.legend()
plt.tight_layout()
plt.savefig(FIGURAS / "03_minero_no_minero.png", dpi=150, bbox_inches="tight")
plt.show()
display(componentes.loc["2026"].round(2).T)
""")
md(r"""
> **Lectura:** la caída de 2026 se explica sobre todo por la **minería**: el IMACEC minero cae entre −11 % y −19 % a/a de julio a septiembre (menor producción, no menor precio: el cobre está en máximos). El **IMACEC no minero**, que representa cerca del 90 % de la economía, sigue creciendo, pero poco (entre −0,6 % y +2,1 % en 2026). La economía no minera no está en recesión, pero tampoco tiene fuerza para compensar la caída minera.
""")

md(r"""
## 4. Indicadores de contexto

Revisamos los indicadores del monitor agrupados por tema. Para comparar variables con unidades distintas usamos variaciones a/a en los precios y las tasas en puntos porcentuales (U2-04: las tasas no se rebasan).
""")
code(r"""
contexto = pd.DataFrame({
    "TPM (%)": panel["tpm"],
    "Inflación 12 meses (%)": panel["inflacion_12m"],
    "Desempleo (%)": panel["desempleo"],
    "IMCE (índice)": panel["imce"],
    "Cobre (USD/lb)": panel["cobre"],
    "Brent (USD/barril)": panel["brent"],
    "Dólar observado (CLP/USD)": panel["dolar"],
    "EPU Chile (índice)": panel["epu"],
}).loc["2018":]

fig, axes = plt.subplots(4, 2, figsize=(13, 11), sharex=True)
for ax, col in zip(axes.ravel(), contexto.columns):
    serie = contexto[col].dropna()
    ax.plot(serie.index, serie, color=COLOR_TREND, lw=1.4)
    ax.scatter([serie.index[-1]], [serie.iloc[-1]], color=COLOR_UDP, zorder=5)
    ax.set_title(f"{col}: {serie.iloc[-1]:,.1f} ({serie.index[-1]:%b-%y})", fontweight="bold", fontsize=10)
axes[0, 1].axhspan(2, 4, color=COLOR_OK, alpha=0.15, label="Rango meta BCCh")
axes[0, 1].legend(loc="upper left", fontsize=8)

# Serie real vs. nominal: TPM real ex post = TPM nominal - inflación de 12 meses.
# Mide qué tan restrictiva es la política monetaria descontando la inflación.
tpm_real = (panel["tpm"] - panel["inflacion_12m"]).loc["2018":].dropna()
axes[0, 0].plot(tpm_real.index, tpm_real, color=COLOR_ALT, lw=1.2, ls="--", label="TPM real ex post")
axes[0, 0].axhline(0, color="black", lw=0.7)
axes[0, 0].legend(loc="upper left", fontsize=8)
axes[1, 1].axhline(50, color="black", lw=0.8, ls="--")   # IMCE: bajo 50 = pesimismo
plt.tight_layout()
plt.savefig(FIGURAS / "04_contexto.png", dpi=150, bbox_inches="tight")
plt.show()
""")
code(r"""
# Último dato de cada indicador frente a su promedio 2011-2019 (lectura tipo semáforo)
ultimo = contexto.apply(lambda s: s.dropna().iloc[-1])
historico = pd.DataFrame({
    "TPM (%)": panel["tpm"], "Inflación 12 meses (%)": panel["inflacion_12m"], "Desempleo (%)": panel["desempleo"],
    "IMCE (índice)": panel["imce"], "Cobre (USD/lb)": panel["cobre"], "Brent (USD/barril)": panel["brent"],
    "Dólar observado (CLP/USD)": panel["dolar"], "EPU Chile (índice)": panel["epu"]}).loc["2011":"2019"].mean()
tabla_contexto = pd.DataFrame({"Último dato": ultimo, "Promedio 2011-2019": historico})
tpm_real_completa = panel["tpm"] - panel["inflacion_12m"]
tabla_contexto.loc["TPM real ex post (%)"] = [tpm_real_completa.dropna().iloc[-1], tpm_real_completa.loc["2011":"2019"].mean()]
display(tabla_contexto.round(2))
""")
md(r"""
> **Lectura de la coyuntura:**
> - **Política monetaria y precios:** la inflación a 12 meses (4,7 % en octubre) está **sobre el rango meta** de 2–4 %, empujada por el alza del petróleo y del dólar. Con eso, el Banco Central mantiene la TPM en 4,5 % y no tiene espacio para bajarla y estimular la actividad. Si miramos la serie **real** en vez de la nominal, la TPM real ex post (TPM − inflación 12 meses) es cercana a **cero**: la política monetaria ya no es contractiva, pero tampoco puede dar un impulso adicional.
> - **Mercado laboral:** el desempleo sube a casi 10 %, por encima de su promedio histórico. Menos empleo significa menos ingreso y menos consumo.
> - **Expectativas:** el IMCE está bajo 50 (pesimismo empresarial) y la incertidumbre de política económica (EPU) es alta, lo que posterga la inversión.
> - **Sector externo:** el cobre está en niveles históricamente altos (6,6 USD/lb, más del doble del promedio 2011–2019), pero la producción minera cae; el Brent se disparó sobre 120 USD el barril y el dólar se acerca a 1.000 pesos, dos golpes a costos y precios.
""")

md(r"""
## 5. Relaciones con la actividad: correlaciones y rezagos

Para el análisis de relaciones transformamos cada predictor según su naturaleza:

| Variable | Transformación | Por qué |
|---|---|---|
| IMCE | Nivel | Es un índice de difusión (50 = neutral), ya acotado |
| TPM | Cambio en 12 meses (pp) | Lo relevante es si la política se está endureciendo o relajando |
| Inflación | 12 meses (%) | Afecta el ingreso real y la reacción del Banco Central |
| Desempleo | Cambio en 12 meses (pp) | La tasa es muy persistente; el cambio refleja el ciclo |
| Cobre, Brent, dólar, comercio, EPU | Variación a/a (%) | Comparable con la variación a/a del IMACEC |

Correlación **no es causalidad**: varias de estas variables responden a la actividad al mismo tiempo que la afectan (U2-04).
""")
code(r"""
relaciones = pd.DataFrame(index=panel.index)
relaciones["IMACEC a/a"] = 100 * (panel["imacec"] / panel["imacec"].shift(12) - 1)
relaciones["IMCE"] = panel["imce"]
relaciones["TPM (cambio 12m)"] = panel["tpm"] - panel["tpm"].shift(12)
relaciones["Inflación 12m"] = panel["inflacion_12m"]
relaciones["Desempleo (cambio 12m)"] = panel["desempleo"] - panel["desempleo"].shift(12)
for nombre, col in [("Cobre a/a", "cobre"), ("Brent a/a", "brent"), ("Dólar a/a", "dolar"),
                    ("Comercio a/a", "comercio"), ("EPU a/a", "epu")]:
    relaciones[nombre] = 100 * (panel[col] / panel[col].shift(12) - 1)
relaciones = relaciones.loc["2011":]

correlaciones = relaciones.corr()
fig, ax = plt.subplots(figsize=(9, 7.5))
im = ax.imshow(correlaciones, cmap="RdBu_r", vmin=-1, vmax=1)
ax.set_xticks(range(len(correlaciones)), correlaciones.columns, rotation=45, ha="right")
ax.set_yticks(range(len(correlaciones)), correlaciones.columns)
ax.grid(False)
for i in range(len(correlaciones)):
    for j in range(len(correlaciones)):
        v = correlaciones.iloc[i, j]
        ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=7.5, color="white" if abs(v) > 0.6 else "black")
fig.colorbar(im)
ax.set_title("Correlaciones entre indicadores (2011-2026)", fontweight="bold")
plt.tight_layout()
plt.savefig(FIGURAS / "05_correlaciones.png", dpi=150, bbox_inches="tight")
plt.show()
""")
md(r"""
### 5.1 ¿Qué variable se mueve antes?

Comparamos el IMACEC a/a de hoy con cada predictor de hace $k$ meses (`shift(k)`, U2-04). Para que la pandemia (caída de −16 % y rebote de +20 %) no domine el resultado, calculamos las correlaciones en dos muestras: 2011–2019 y 2022–2026.
""")
code(r"""
predictores = ["IMCE", "TPM (cambio 12m)", "Inflación 12m", "Desempleo (cambio 12m)", "Cobre a/a", "Comercio a/a", "EPU a/a"]
rezagos = range(0, 13)

fig, axes = plt.subplots(1, 2, figsize=(14, 4.6), sharey=True)
tabla_rezagos = {}
for ax, (etiqueta, (a, b)) in zip(axes, {"2011-2019": ("2011", "2019"), "2022-2026": ("2022", "2026")}.items()):
    tramo = relaciones.loc[a:b]
    corr_k = pd.DataFrame({p: [tramo["IMACEC a/a"].corr(tramo[p].shift(k)) for k in rezagos] for p in predictores}, index=rezagos)
    corr_k.plot(ax=ax, lw=1.6, marker="o", ms=3, legend=(etiqueta == "2022-2026"))
    ax.axhline(0, color="black", lw=0.8)
    ax.set_title(f"IMACEC a/a de hoy vs. predictor de hace k meses ({etiqueta})", fontweight="bold", fontsize=10)
    ax.set_xlabel("k (meses de rezago)")
    tabla_rezagos[etiqueta] = corr_k.loc[[1, 3, 6, 12]]
axes[1].legend(fontsize=8, loc="lower left")
plt.tight_layout()
plt.savefig(FIGURAS / "06_correlaciones_rezagos.png", dpi=150, bbox_inches="tight")
plt.show()
display(pd.concat(tabla_rezagos, axis=1).T.round(2))
""")
md(r"""
> **Lectura y mecanismos económicos:**
> - **IMCE (expectativas):** es el predictor más claro antes de la pandemia (correlación de 0,66 con 1 mes de rezago y 0,61 con 3). Cuando los empresarios esperan más demanda, producen, invierten y contratan más. Desde 2022 la relación se debilita (0,22).
> - **TPM:** en 2011–2019 los aumentos de la TPM coinciden con más actividad (0,46), porque el Banco Central **reacciona** a una economía que crece. En 2022–2026 la relación se vuelve negativa (−0,41 a 3 meses y −0,48 a 6 meses), como predice la teoría: la política restrictiva de 2022–2023 enfrió la economía con rezago. La correlación no aísla un efecto causal.
> - **Inflación:** casi no se relaciona con la actividad antes de 2020, pero desde 2022 la relación es negativa (−0,2 a −0,3): la inflación alta reduce el ingreso real y obliga a mantener la TPM alta.
> - **Desempleo:** su aumento coincide con menor actividad en ambos períodos (−0,50 y −0,45 con 1 mes): es el canal ingreso–consumo.
> - **Comercio:** se mueve casi al mismo tiempo que el IMACEC (es parte de la actividad), por eso aporta poco como indicador adelantado.
> - **Cobre y EPU:** antes de 2020 el cobre se relacionaba positivamente con la actividad futura (0,48 a 12 meses: ingresos externos e inversión minera), pero desde 2022 la relación desaparece. La EPU tiene relaciones débiles y que cambian de signo.
>
> **Conclusión para la modelación:** las relaciones existen pero **no son estables en el tiempo**. Esto anticipa que un modelo con muchas variables explicativas puede costarle pronosticar mejor que un modelo de series de tiempo.
""")

md(r"""
## 6. Estacionariedad

Antes de modelar aplicamos el test **ADF** (U2-03): $H_0$ = raíz unitaria. Si $p < 0{,}05$ se rechaza y la serie es estacionaria.
""")
code(r"""
def test_adf(serie):
    resultado = adfuller(serie.dropna(), autolag="AIC")
    return {"Estadístico ADF": resultado[0], "p-value": resultado[1],
            "Conclusión": "Estacionaria" if resultado[1] < 0.05 else "No estacionaria"}

candidatas = {"IMACEC (log nivel)": np.log(panel["imacec"]).loc["2011":],
              **{col: relaciones[col] for col in relaciones.columns}}
tabla_adf = pd.DataFrame({nombre: test_adf(serie) for nombre, serie in candidatas.items()}).T
display(tabla_adf.style.format({"Estadístico ADF": "{:.3f}", "p-value": "{:.3f}"}))
""")
md(r"""
> **Lectura:** el **logaritmo del IMACEC no es estacionario** (tiene tendencia), por eso el SARIMA del notebook 2 lo diferencia (d = 1 y D = 1). La **variación a/a del IMACEC sí es estacionaria**, y es la variable que pronostican los demás modelos. Entre los predictores, la mayoría son estacionarios con estas transformaciones. Las excepciones son la **inflación 12 meses** (p = 0,24) y las variaciones a/a del **Brent** y del **dólar**, que quedan en el límite (p ≈ 0,07): son series muy persistentes en una muestra corta que incluye la ola inflacionaria de 2021–2022. Las mantenemos porque el portafolio exige incluir la inflación y porque solo entran rezagadas en modelos regularizados, cuya penalización y validación temporal controlan el riesgo de relaciones espurias.
>
> **Síntesis del diagnóstico:** la actividad está **estancada** (a/a promedio de −0,5 % en 2026 y serie desestacionalizada plana), arrastrada por la caída de la producción minera, con una economía no minera que crece poco, un mercado laboral débil, expectativas pesimistas y una inflación sobre la meta que deja poco espacio a la política monetaria. El viento a favor más claro es el alto precio del cobre.
""")

construir("01_coyuntura_y_relaciones.ipynb", c1)

# =====================================================================================
# NOTEBOOK 2: MODELOS, EVALUACIÓN FUERA DE MUESTRA Y PROYECCIÓN
# =====================================================================================
c2 = []
md = lambda t: c2.append(("md", t))
code = lambda t: c2.append(("code", t))

md(ENCABEZADO)
md(r"""
# Hito 3 · Notebook 2: Modelos, evaluación fuera de muestra y proyección

**Objetivo:** pronosticar la variación interanual del IMACEC, evaluar los modelos **fuera de muestra** contra un **benchmark ingenuo** y entregar la proyección a 12 meses con sus riesgos.

| Modelo | Tipo | Variables | Clase de referencia |
|---|---|---|---|
| Ingenuo (caminata aleatoria) | Benchmark | El último a/a observado | U4-02 |
| Media histórica | Benchmark | Promedio de los a/a pasados | U4-03 |
| AR(p) | Serie de tiempo | Rezagos del a/a ($p$ por AIC) | U4-02 |
| **SARIMA** | Serie de tiempo | Log del IMACEC, con estacionalidad | U2-04 |
| **Lasso** | Explicativas, regularizado | Rezagos de 10 series | U4-03 |
| **Random Forest** | Explicativas, machine learning | Rezagos de 10 series | U4-05 |

**Reglas para evitar el sesgo de anticipación (*look-ahead bias*):** predictores siempre rezagados, partición cronológica, hiperparámetros elegidos solo con el entrenamiento, validación con `TimeSeriesSplit` y reestimación con ventana expansiva.
""")
md("## 0. Preparación del entorno")
code(PREPARACION + r"""
import statsmodels.api as sm
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.stats.diagnostic import acorr_ljungbox
from sklearn.linear_model import LassoCV
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.base import clone
from sklearn.model_selection import TimeSeriesSplit, GridSearchCV
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_squared_error, mean_absolute_error
from threadpoolctl import threadpool_limits

threadpool_limits(1)   # igual que en U4-03: evita que la validación cruzada se ralentice
SEMILLA = 42           # para que el Random Forest entregue siempre los mismos resultados

# statsmodels vuelve a activar sus avisos de convergencia al importarse; los silenciamos de nuevo.
# Algunos candidatos del SARIMA avisan que la optimización no convergió del todo: por eso el AIC
# se usa como guía y el modelo elegido se valida con sus residuos y fuera de muestra.
warnings.filterwarnings("ignore")
""")

md(r"""
## 1. Datos y construcción de predictores

Leemos el panel mensual desde la base SQL (vista `vista_mensual`) y construimos la variable objetivo y los predictores con las transformaciones justificadas en el notebook 1.

**¿Por qué todos los predictores entran con rezago 1?** El IMACEC de un mes se publica al inicio del segundo mes siguiente. Cuando se conoce el IMACEC de $t-1$, ya están publicados todos los demás datos de $t-1$ (IPC, desempleo, IMCE, precios y tasas). Por eso, pronosticar el mes $t$ con información de $t-1$ es un pronóstico realista: nunca usa un dato que no se conocía.
""")
code(r"""
engine = datos.obtener_engine()
datos.crear_vistas(engine)
panel = datos.cargar_panel(engine)

# Variable objetivo y predictores transformados (ver notebook 1, sección 5)
f = pd.DataFrame(index=panel.index)
f["imacec_aa"] = 100 * (panel["imacec"] / panel["imacec"].shift(12) - 1)
f["imce"] = panel["imce"]
f["tpm_d12"] = panel["tpm"] - panel["tpm"].shift(12)
f["inflacion_12m"] = panel["inflacion_12m"]
f["desempleo_d12"] = panel["desempleo"] - panel["desempleo"].shift(12)
for col in ["cobre", "brent", "dolar", "comercio", "epu"]:
    f[f"{col}_aa"] = 100 * (panel[col] / panel[col].shift(12) - 1)
series = list(f.columns)

# Rezagos 1 a 6 de cada serie: los usamos para comparar especificaciones con AIC y BIC
X_lags = pd.DataFrame(index=f.index)
for col in series:
    for lag in range(1, 7):
        X_lags[f"{col}_lag{lag}"] = f[col].shift(lag)

ULTIMO_IMACEC = panel["imacec"].last_valid_index()
df = pd.concat([f["imacec_aa"].rename("y"), X_lags], axis=1).dropna().loc[:ULTIMO_IMACEC]
print(f"Muestra de modelación: {df.index[0]:%Y-%m} a {df.index[-1]:%Y-%m} ({len(df)} meses)")
""")
md(r"""
## 2. Partición cronológica

- **Entrenamiento inicial:** desde el primer mes con todos los rezagos hasta **diciembre de 2018**.
- **Evaluación fuera de muestra:** **enero de 2019 a septiembre de 2026** (93 meses).

Elegimos 2019 para que la evaluación cubra tres etapas muy distintas: un año normal, la pandemia (2020–2021) y la desaceleración reciente. Nunca se mezclan meses al azar (U2-05).
""")
code(r"""
inicio_oos = df.index.get_loc(pd.Timestamp("2019-01-01"))
train = df.iloc[:inicio_oos]
print(f"Entrenamiento: {train.index[0]:%Y-%m} a {train.index[-1]:%Y-%m} ({len(train)} meses)")
print(f"Evaluación:    {df.index[inicio_oos]:%Y-%m} a {df.index[-1]:%Y-%m} ({len(df) - inicio_oos} meses)")

fig, ax = plt.subplots(figsize=(13, 3.6))
ax.plot(train.index, train["y"], color=COLOR_TREND, lw=1.2, label="Entrenamiento")
ax.plot(df.index[inicio_oos:], df["y"].iloc[inicio_oos:], color=COLOR_ALT, lw=1.2, label="Evaluación fuera de muestra")
ax.axvline(df.index[inicio_oos], color="red", ls="--")
ax.set_title("Partición cronológica del IMACEC a/a (%)", fontweight="bold")
ax.legend(loc="lower left")
plt.tight_layout(); plt.show()
""")

md(r"""
## 3. ¿Cuántos rezagos? Econometría frente a ciencia de datos

Como en U4-05, comparamos modelos lineales con 1 a 6 rezagos de las 10 series usando **solo el entrenamiento** y la **misma muestra** para todos (si no, los AIC no son comparables).
""")
code(r"""
filas = []
for p in range(1, 7):
    cols_p = [f"{col}_lag{lag}" for col in series for lag in range(1, p + 1)]
    mco = sm.OLS(train["y"], sm.add_constant(train[cols_p])).fit()
    filas.append({"Rezagos por serie": p, "Predictores": len(cols_p), "Meses por parámetro": len(train) / (len(cols_p) + 1),
                  "AIC": mco.aic, "BIC": mco.bic})
tabla_ic = pd.DataFrame(filas).set_index("Rezagos por serie")
display(tabla_ic.round(1))
print(f"AIC elige {tabla_ic['AIC'].idxmin()} rezagos; BIC elige {tabla_ic['BIC'].idxmin()}")
""")
md(r"""
> **Decisión:** el AIC elige 6 rezagos, es decir 60 predictores para 88 meses de entrenamiento (menos de 1,5 meses por parámetro): un modelo así memoriza el ruido. El **BIC elige 1 rezago por serie (10 predictores)**, que es lo que usamos en Lasso y Random Forest. Es la misma lección de U4-05: con pocos datos, los conjuntos pequeños elegidos antes de estimar pronostican mejor.
""")
code(r"""
X_cols = [f"{col}_lag1" for col in series]   # 10 predictores: el rezago 1 de cada serie
display(train[["y"] + X_cols].tail(3).round(2))
""")

md(r"""
## 4. Modelo de series de tiempo: SARIMA

El IMACEC tiene **tendencia** (ADF no rechaza la raíz unitaria en el log nivel) y **estacionalidad** fuerte. Por eso modelamos el **log del índice** con un SARIMA con una diferencia regular y una estacional ($d = 1$, $D = 1$), y después convertimos el pronóstico del nivel en variación a/a. El orden se elige con **AIC sobre el entrenamiento** (U2-03), partiendo del "modelo aerolínea" de U2-04.
""")
code(r"""
log_imacec = np.log(panel["imacec"]).loc[:ULTIMO_IMACEC]
log_train = log_imacec.loc[:"2018-12-01"]

resultados_sarima = []
for orden in [(0, 1, 1), (1, 1, 0), (1, 1, 1), (2, 1, 0)]:
    for orden_est in [(0, 1, 1, 12), (1, 1, 0, 12), (1, 1, 1, 12)]:
        ajuste = SARIMAX(log_train, order=orden, seasonal_order=orden_est).fit(disp=False)
        resultados_sarima.append({"Modelo": f"SARIMA{orden}x{orden_est}", "orden": orden, "estacional": orden_est,
                                  "AIC": ajuste.aic, "BIC": ajuste.bic})
tabla_sarima = pd.DataFrame(resultados_sarima).sort_values("AIC").reset_index(drop=True)
display(tabla_sarima[["Modelo", "AIC", "BIC"]].round(1))

ORDEN, ORDEN_EST = tabla_sarima.loc[0, "orden"], tabla_sarima.loc[0, "estacional"]
print(f"Elegido por AIC: SARIMA{ORDEN}x{ORDEN_EST}")
""")
code(r"""
# Diagnóstico de residuos del modelo elegido (U2-03): deberían ser ruido blanco
sarima_train = SARIMAX(log_train, order=ORDEN, seasonal_order=ORDEN_EST).fit(disp=False)
print(sarima_train.summary().tables[1])
lb = acorr_ljungbox(sarima_train.resid.iloc[13:], lags=[6, 12], return_df=True)
display(lb.round(3))
""")
md(r"""
> **Lectura:** el AIC elige un SARIMA(2,1,0)×(0,1,1)₁₂: dos rezagos autorregresivos de la variación mensual más un componente de media móvil estacional, que recoge el patrón que se repite cada año. Los p-values de Ljung-Box sobre 0,05 indican que los residuos no tienen autocorrelación relevante: el modelo captura la dinámica de la serie.
""")

md(r"""
## 5. Modelos con variables explicativas: hiperparámetros sin mirar el futuro

- **Lasso (U4-03):** `Pipeline` con `StandardScaler` (la penalización depende de la escala) y `LassoCV` con `TimeSeriesSplit(5)`. El $\lambda$ se vuelve a elegir en cada reestimación, solo con datos pasados.
- **Random Forest (U4-05):** 500 árboles. `max_features` y `min_samples_leaf` se eligen **una sola vez con el entrenamiento inicial** usando `GridSearchCV` y `TimeSeriesSplit`. No usamos el error *out-of-bag* porque no respeta el orden del tiempo.
""")
code(r"""
tscv = TimeSeriesSplit(n_splits=5)
grilla_lasso = np.logspace(-3, 2, 50)

bosque = Pipeline([("bosque", RandomForestRegressor(n_estimators=500, random_state=SEMILLA, n_jobs=-1))])
grilla_bosque = {"bosque__max_features": [0.33, 0.66, 1.0], "bosque__min_samples_leaf": [5, 10, 20]}
busqueda_bosque = GridSearchCV(bosque, grilla_bosque, cv=tscv, scoring="neg_root_mean_squared_error")
busqueda_bosque.fit(train[X_cols], train["y"])
print("Mejores hiperparámetros del bosque:", busqueda_bosque.best_params_)
print(f"RMSE de validación temporal: {-busqueda_bosque.best_score_:.3f} pp")
""")

md(r"""
## 6. Pronóstico fuera de muestra (*walk-forward*, un mes adelante)

Simulamos a un analista que, desde enero de 2019, pronostica cada mes la variación a/a del mes siguiente (U4-03, U4-05):

1. **Ventana expansiva:** el entrenamiento parte en 2011 y crece.
2. **Reestimación anual:** al inicio de cada año se reestiman todos los modelos con la historia disponible.
3. **SARIMA:** sus parámetros se reestiman cada enero; durante el año se incorporan los datos nuevos sin reestimar (`append(..., refit=False)`), igual que haría un analista que actualiza el modelo cada mes.
4. **Ingenuo:** pronostica que el a/a del mes será igual al último observado.
""")
code(r"""
imacec_nivel = panel["imacec"]
pronosticos, hiper = [], []
for inicio_bloque in range(inicio_oos, len(df), 12):
    historia = df.iloc[:inicio_bloque]
    futuro = df.iloc[inicio_bloque:inicio_bloque + 12]
    bloque = pd.DataFrame({"Observado": futuro["y"]}, index=futuro.index)

    # Benchmarks: caminata aleatoria (último a/a) y media histórica
    bloque["Ingenuo"] = futuro["imacec_aa_lag1"]
    bloque["Media histórica"] = historia["y"].mean()

    # AR(p): p de 1 a 6 elegido por AIC con la historia disponible (misma muestra para todos)
    ajustes_ar = {p: sm.OLS(historia["y"], sm.add_constant(historia[[f"imacec_aa_lag{l}" for l in range(1, p + 1)]])).fit()
                  for p in range(1, 7)}
    p_opt = min(ajustes_ar, key=lambda p: ajustes_ar[p].aic)
    X_ar = sm.add_constant(futuro[[f"imacec_aa_lag{l}" for l in range(1, p_opt + 1)]], has_constant="add")
    bloque["AR(p)"] = ajustes_ar[p_opt].predict(X_ar)

    # SARIMA: reestimado con la historia; luego se agregan los meses del bloque uno a uno
    sarima = SARIMAX(log_imacec.loc[:historia.index[-1]], order=ORDEN, seasonal_order=ORDEN_EST).fit(disp=False)
    pron_sarima = []
    for fecha in futuro.index:
        nivel = np.exp(sarima.forecast(1).iloc[0])
        pron_sarima.append(100 * (nivel / imacec_nivel.loc[fecha - pd.DateOffset(months=12)] - 1))
        sarima = sarima.append(log_imacec.loc[[fecha]], refit=False)
    bloque["SARIMA"] = pron_sarima

    # Lasso: lambda por validación temporal en cada reestimación
    lasso = Pipeline([("escala", StandardScaler()),
                      ("lasso", LassoCV(alphas=grilla_lasso, cv=tscv, max_iter=20000))])
    lasso.fit(historia[X_cols], historia["y"])
    bloque["Lasso"] = lasso.predict(futuro[X_cols])

    # Random Forest: copia sin entrenar con los hiperparámetros elegidos en el entrenamiento inicial
    rf = clone(busqueda_bosque.best_estimator_).fit(historia[X_cols], historia["y"])
    bloque["Random Forest"] = rf.predict(futuro[X_cols])

    pronosticos.append(bloque)
    hiper.append({"Año": futuro.index[0].year, "p del AR (AIC)": p_opt, "lambda Lasso": lasso["lasso"].alpha_,
                  "Variables Lasso ≠ 0": int((lasso["lasso"].coef_ != 0).sum())})

eval_df = pd.concat(pronosticos)
display(pd.DataFrame(hiper).set_index("Año").T.round(3))
display(eval_df.tail(6).round(2))
""")
md(r"""
### 6.1 Métricas fuera de muestra

RMSE y MAE en puntos porcentuales de variación a/a, y $R^2_{oos} = 1 - \text{MSE}_{\text{modelo}}/\text{MSE}_{\text{ingenuo}}$ (Campbell y Thompson, 2008). Un $R^2_{oos}$ positivo significa que el modelo se equivoca menos que el benchmark ingenuo.
""")
code(r"""
MODELOS = ["Ingenuo", "Media histórica", "AR(p)", "SARIMA", "Lasso", "Random Forest"]

def tabla_metricas(e):
    mse_ingenuo = mean_squared_error(e["Observado"], e["Ingenuo"])
    filas = []
    for nombre in MODELOS:
        mse = mean_squared_error(e["Observado"], e[nombre])
        filas.append({"Modelo": nombre, "RMSE (pp)": np.sqrt(mse),
                      "MAE (pp)": mean_absolute_error(e["Observado"], e[nombre]),
                      "R² OOS vs. ingenuo (%)": 100 * (1 - mse / mse_ingenuo)})
    return pd.DataFrame(filas).set_index("Modelo")

metricas = tabla_metricas(eval_df)
metricas.to_csv(RESULTADOS / "metricas_oos.csv")
eval_df.to_csv(RESULTADOS / "pronosticos_oos.csv")
print("Evaluación enero 2019 – septiembre 2026 (93 meses, mismos meses para todos los modelos)")
display(metricas.round(3))
""")
code(r"""
# Por etapas: la pandemia puede dominar el promedio
etapas = {"2019": ("2019", "2019"), "2020-2021 (pandemia)": ("2020", "2021"),
          "2022-2026": ("2022", "2026"), "Total sin 2020-2021": None}
tabla_etapas = {}
for etapa, rango in etapas.items():
    tramo = eval_df.drop(eval_df.loc["2020":"2021"].index) if rango is None else eval_df.loc[rango[0]:rango[1]]
    tabla_etapas[etapa] = tabla_metricas(tramo)["R² OOS vs. ingenuo (%)"]
tabla_etapas = pd.DataFrame(tabla_etapas)
tabla_etapas.to_csv(RESULTADOS / "r2oos_por_etapa.csv")
display(tabla_etapas.round(1))
""")
code(r"""
fig, axes = plt.subplots(2, 1, figsize=(13, 8.5))
for ax, (desde, hasta, titulo) in zip(axes, [("2019", "2026", "2019-2026"), ("2022", "2026", "2022-2026 (zoom sin pandemia)")]):
    tramo = eval_df.loc[desde:hasta]
    ax.plot(tramo.index, tramo["Observado"], color="black", lw=1.8, label="Observado")
    ax.plot(tramo.index, tramo["Ingenuo"], color=COLOR_GRAY, ls=":", lw=1.4, label="Ingenuo")
    ax.plot(tramo.index, tramo["SARIMA"], color=COLOR_UDP, lw=1.6, label="SARIMA")
    ax.plot(tramo.index, tramo["Lasso"], color=COLOR_OK, lw=1.2, ls="--", label="Lasso")
    ax.plot(tramo.index, tramo["Random Forest"], color=COLOR_TREND, lw=1.2, ls="-.", label="Random Forest")
    ax.axhline(0, color="black", lw=0.7)
    ax.set_title(f"IMACEC a/a: observado vs. pronósticos un mes adelante, {titulo}", fontweight="bold")
    ax.set_ylabel("%")
axes[0].legend(ncol=5, fontsize=9, loc="upper left")
plt.tight_layout()
plt.savefig(FIGURAS / "07_pronosticos_oos.png", dpi=150, bbox_inches="tight")
plt.show()
""")
md(r"""
> **Lectura de los resultados (un mes adelante):**
> 1. **El SARIMA es el único modelo que le gana al ingenuo en el total (R²oos de 5,4 %) y en todas las etapas**: 12 % en 2019, 3,9 % en la pandemia y 5,7 % en 2022–2026. La mejora es moderada, pero consistente. El AR(p) solo le gana al ingenuo en 2019, por poco.
> 2. **El ingenuo es un benchmark exigente:** la variación a/a es muy persistente, así que repetir el último dato ya es un buen pronóstico.
> 3. **Los modelos con variables explicativas no le ganan al ingenuo.** Lasso y Random Forest pierden incluso sin la pandemia. Las relaciones del notebook 1 cambian entre períodos y, con unos 90 meses de entrenamiento, el ruido de estimarlas pesa más que la información que aportan.
> 4. **El Random Forest falla mucho en la pandemia:** un árbol pronostica promedios de meses que ya vio y **no extrapola** (U4-05), así que no podía anticipar caídas de −16 % ni rebotes de +20 %.
> 5. **La media histórica es el peor modelo:** la actividad de los últimos años crece bastante menos que el promedio 2011–2019.
>
> No ganarle al benchmark con los modelos de machine learning **no es un error**: es un resultado válido y lo reportamos tal cual.
""")

md(r"""
### 6.2 ¿Qué variables usa Lasso?

Aunque Lasso no le gana al ingenuo, sus coeficientes muestran qué información macro tiene más relación con la actividad del mes siguiente. Lo estimamos con toda la muestra. Los coeficientes están **estandarizados** (efecto de subir una desviación estándar) y **no son causales** (U4-04).
""")
code(r"""
lasso_final = Pipeline([("escala", StandardScaler()),
                        ("lasso", LassoCV(alphas=grilla_lasso, cv=tscv, max_iter=20000))]).fit(df[X_cols], df["y"])
coef = pd.Series(lasso_final["lasso"].coef_, index=X_cols)
coef = coef[coef.abs() > 1e-8].sort_values()
display(coef.round(3).to_frame("Coeficiente (pp por 1 desv. estándar)"))
print(f"lambda elegido: {lasso_final['lasso'].alpha_:.3f}")
""")

md(r"""
## 7. ¿Y a más de un mes? SARIMA frente al ingenuo según el horizonte

La pregunta pide una proyección a **12 meses**. Por eso evaluamos el SARIMA también a horizontes de 1 a 12 meses: desde cada mes de la evaluación pronosticamos los 12 meses siguientes y los comparamos con el ingenuo, que repite el último a/a observado. Mismas reglas: parámetros reestimados cada diciembre con la historia disponible y datos agregados mes a mes.
""")
code(r"""
filas_h = []
aa_obs = f["imacec_aa"]
sarima = None
for origen in pd.date_range("2018-12-01", ULTIMO_IMACEC - pd.DateOffset(months=1), freq="MS"):
    if sarima is None or origen.month == 12:
        sarima = SARIMAX(log_imacec.loc[:origen], order=ORDEN, seasonal_order=ORDEN_EST).fit(disp=False)
    else:
        sarima = sarima.append(log_imacec.loc[[origen]], refit=False)
    trayectoria = np.exp(sarima.forecast(12))
    for h, (fecha, nivel) in enumerate(trayectoria.items(), start=1):
        if fecha > ULTIMO_IMACEC:
            break
        filas_h.append({"h": h, "fecha": fecha, "Observado": aa_obs.loc[fecha],
                        "SARIMA": 100 * (nivel / imacec_nivel.loc[fecha - pd.DateOffset(months=12)] - 1),
                        "Ingenuo": aa_obs.loc[origen]})
eval_h = pd.DataFrame(filas_h)

def metricas_h(e):
    return pd.DataFrame({h: {"RMSE SARIMA": np.sqrt(mean_squared_error(g["Observado"], g["SARIMA"])),
                             "RMSE Ingenuo": np.sqrt(mean_squared_error(g["Observado"], g["Ingenuo"])),
                             "R² OOS (%)": 100 * (1 - mean_squared_error(g["Observado"], g["SARIMA"])
                                                    / mean_squared_error(g["Observado"], g["Ingenuo"])),
                             "Pronósticos": len(g)}
                         for h, g in e.groupby("h")}).T

tabla_h = metricas_h(eval_h)
tabla_h_sin = metricas_h(eval_h[~eval_h["fecha"].between("2020-01-01", "2021-12-01")])
tabla_h.to_csv(RESULTADOS / "sarima_por_horizonte.csv")
display(pd.concat({"Total": tabla_h, "Sin 2020-2021": tabla_h_sin}, axis=1).loc[[1, 3, 6, 9, 12]].round(2))

fig, ax = plt.subplots(figsize=(10, 4))
ax.plot(tabla_h.index, tabla_h["RMSE SARIMA"], marker="o", color=COLOR_UDP, label="SARIMA (total)")
ax.plot(tabla_h.index, tabla_h["RMSE Ingenuo"], marker="o", color=COLOR_GRAY, ls=":", label="Ingenuo (total)")
ax.plot(tabla_h_sin.index, tabla_h_sin["RMSE SARIMA"], marker="s", color=COLOR_UDP, alpha=0.5, label="SARIMA (sin 2020-21)")
ax.plot(tabla_h_sin.index, tabla_h_sin["RMSE Ingenuo"], marker="s", color=COLOR_GRAY, alpha=0.5, ls=":", label="Ingenuo (sin 2020-21)")
ax.set_xlabel("Horizonte (meses)"); ax.set_ylabel("RMSE (pp de a/a)")
ax.set_title("Error de pronóstico según el horizonte", fontweight="bold")
ax.legend(fontsize=8)
plt.tight_layout()
plt.savefig(FIGURAS / "08_rmse_horizonte.png", dpi=150, bbox_inches="tight")
plt.show()
""")
md(r"""
> **Lectura:** el error crece con el horizonte para ambos modelos, como es esperable, pero **la ventaja del SARIMA crece mucho**: su R²oos frente al ingenuo pasa de 5 % a un mes a cerca de 45 % entre 3 y 12 meses (y hasta 78 % sin la pandemia). Repetir el último a/a funciona a un mes, pero a varios meses ignora que la actividad vuelve hacia su ritmo habitual y el patrón estacional que el SARIMA sí modela. Por eso usamos el SARIMA para la proyección a 12 meses, **siempre con intervalos amplios**: a un año plazo su RMSE es de 8 pp en el total y de 3 pp sin la pandemia.
""")

md(r"""
## 8. Proyección octubre 2026 – septiembre 2027

Reestimamos el SARIMA con **toda la muestra** (hasta septiembre de 2026) y proyectamos 12 meses. El intervalo del nivel se transforma a variación a/a dividiendo por el IMACEC de hace 12 meses, que ya es conocido para todo el horizonte. Comparamos con el ingenuo, que mantiene el último a/a observado.

La proyección se guarda también como tabla en la base SQL (`proyeccion_imacec`), para que el dashboard la lea desde la base.
""")
code(r"""
sarima_final = SARIMAX(log_imacec, order=ORDEN, seasonal_order=ORDEN_EST).fit(disp=False)
pron = sarima_final.get_forecast(12)
nivel = np.exp(pron.predicted_mean)
ic95 = np.exp(pron.conf_int(alpha=0.05))
ic80 = np.exp(pron.conf_int(alpha=0.20))
base_12 = imacec_nivel.reindex(nivel.index - pd.DateOffset(months=12)).values   # IMACEC de hace 12 meses (observado)

proyeccion = pd.DataFrame({
    "nivel": nivel.values,
    "aa_sarima": 100 * (nivel.values / base_12 - 1),
    "aa_inf95": 100 * (ic95.iloc[:, 0].values / base_12 - 1), "aa_sup95": 100 * (ic95.iloc[:, 1].values / base_12 - 1),
    "aa_inf80": 100 * (ic80.iloc[:, 0].values / base_12 - 1), "aa_sup80": 100 * (ic80.iloc[:, 1].values / base_12 - 1),
    "aa_ingenuo": aa_obs.loc[ULTIMO_IMACEC],
}, index=nivel.index.rename("mes"))

proyeccion.to_csv(RESULTADOS / "proyeccion_12m.csv")
proyeccion.reset_index().assign(mes=lambda d: d["mes"].dt.strftime("%Y-%m-%d")).to_sql(
    "proyeccion_imacec", engine, if_exists="replace", index=False)
eval_df.reset_index(names="mes").assign(mes=lambda d: d["mes"].dt.strftime("%Y-%m-%d")).to_sql(
    "pronosticos_oos", engine, if_exists="replace", index=False)

tabla_proy = proyeccion[["aa_sarima", "aa_inf80", "aa_sup80", "aa_inf95", "aa_sup95", "aa_ingenuo"]].copy()
tabla_proy.index = tabla_proy.index.strftime("%b-%Y")
display(tabla_proy.round(2))
""")
code(r"""
# Crecimiento anual implícito: promedio de los 12 a/a de cada año calendario
aa_anual = pd.concat([aa_obs.loc[:ULTIMO_IMACEC], proyeccion["aa_sarima"]])
nivel_anual = pd.concat([imacec_nivel.loc[:ULTIMO_IMACEC], proyeccion["nivel"]])
crec_2026 = 100 * (nivel_anual.loc["2026"].mean() / nivel_anual.loc["2025"].mean() - 1)
print(f"Crecimiento del IMACEC proyectado para 2026 (promedio anual): {crec_2026:.2f}%")
print(f"Promedio de la variación a/a proyectada oct-2026 a sep-2027: {proyeccion['aa_sarima'].mean():.2f}%")
print(f"Variación a/a proyectada para septiembre de 2027: {proyeccion['aa_sarima'].iloc[-1]:.2f}% "
      f"(IC 80%: {proyeccion['aa_inf80'].iloc[-1]:.1f}% a {proyeccion['aa_sup80'].iloc[-1]:.1f}%)")

fig, ax = plt.subplots(figsize=(13, 4.8))
hist = aa_obs.loc["2023":ULTIMO_IMACEC]
ax.plot(hist.index, hist, color="black", lw=1.8, label="IMACEC a/a observado")
ax.plot(proyeccion.index, proyeccion["aa_sarima"], color=COLOR_UDP, lw=2.2, marker="o", ms=3, label="Proyección SARIMA")
ax.fill_between(proyeccion.index, proyeccion["aa_inf95"], proyeccion["aa_sup95"], color=COLOR_UDP, alpha=0.12, label="IC 95%")
ax.fill_between(proyeccion.index, proyeccion["aa_inf80"], proyeccion["aa_sup80"], color=COLOR_UDP, alpha=0.22, label="IC 80%")
ax.plot(proyeccion.index, proyeccion["aa_ingenuo"], color=COLOR_GRAY, ls=":", lw=2, label="Benchmark ingenuo")
ax.axhline(0, color="black", lw=0.8)
ax.set_title("Proyección de la variación interanual del IMACEC, oct-2026 a sep-2027", fontweight="bold")
ax.set_ylabel("%"); ax.legend(loc="upper left", fontsize=9, ncol=3)
plt.tight_layout()
plt.savefig(FIGURAS / "09_proyeccion.png", dpi=150, bbox_inches="tight")
plt.show()
""")
md(r"""
> **Lectura de la proyección:** el SARIMA proyecta que la variación a/a **se mantiene cerca de cero hasta fines de 2026** (−0,3 % en octubre y −1,4 % en diciembre), con lo que **2026 cerraría con una caída de 0,5 %** del IMACEC. Durante 2027 la actividad se recuperaría gradualmente, con variaciones de entre 0 % y 3 %, en parte por la **base de comparación baja** de 2026. El promedio de los 12 meses proyectados es de **+0,8 %**, frente al −0,1 % que supone el ingenuo. Los intervalos son amplios (a 12 meses, el de 80 % va de −6 % a +9 %): el modelo se estimó con una muestra que incluye la pandemia, que agranda la varianza estimada.

## 9. Riesgos del escenario

La proyección del SARIMA solo usa la historia del IMACEC. Los indicadores del notebook 1 nos dicen hacia dónde podrían desviarse los resultados:

**Riesgos a la baja (crecimiento menor al proyectado):**
- **Shock del petróleo:** el Brent sobre 120 USD encarece el transporte y la energía, y presiona la inflación, que ya está sobre la meta.
- **Política monetaria sin espacio:** con inflación de 4,7 % el Banco Central difícilmente bajará la TPM (4,5 %) pronto. La tasa real ya está cerca de cero, así que no frena la economía, pero tampoco habrá un impulso monetario que la reactive; si la inflación sigue subiendo, incluso podría tener que subirla.
- **Mercado laboral débil:** el desempleo cerca de 10 % resta ingreso y consumo.
- **Expectativas e incertidumbre:** IMCE pesimista y EPU alta postergan la inversión.

**Riesgos al alza (crecimiento mayor):**
- **Normalización de la minería:** la producción minera cae cerca de 14 % a/a en septiembre de 2026, una base de comparación muy baja. Con el cobre sobre 6,5 USD/lb hay fuertes incentivos para recuperar producción, y un rebote minero subiría el IMACEC total más de lo proyectado.
- **Recortes de la TPM** si la inflación del petróleo resulta transitoria.
- **Base de comparación baja:** como 2026 fue un año débil, cualquier recuperación se verá amplificada en la variación a/a de 2027.

> El trabajo es un ejercicio académico; la proyección no es un pronóstico oficial.
""")

construir("02_modelos_y_pronostico.ipynb", c2)
