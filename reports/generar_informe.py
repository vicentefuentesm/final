"""
Genera el informe final del Hito 3 en PDF (docs/Informe_Final_Hito3_IMACEC.pdf).

Las tablas se leen de reports/resultados/*.csv y las figuras de reports/figuras/,
que producen los notebooks. Así las cifras del informe coinciden con el código.

Uso (desde la raíz del repositorio, después de ejecutar los notebooks):
    python reports/generar_informe.py
"""
from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

RAIZ = Path(__file__).resolve().parents[1]
FIG = RAIZ / "reports" / "figuras"
RES = RAIZ / "reports" / "resultados"
SALIDA = RAIZ / "docs" / "Informe_Final_Hito3_IMACEC.pdf"

# Fuentes: Cambria si el computador es Windows; si no (Mac o Linux), DejaVu Sans,
# que viene incluida con matplotlib y tiene todos los símbolos que usamos (λ, ², −, ≈).
try:
    F = "C:/Windows/Fonts/"
    pdfmetrics.registerFont(TTFont("Cam", F + "cambria.ttc", subfontIndex=0))
    pdfmetrics.registerFont(TTFont("Cam-B", F + "cambriab.ttf"))
    pdfmetrics.registerFont(TTFont("Cam-I", F + "cambriai.ttf"))
    pdfmetrics.registerFont(TTFont("Cam-BI", F + "cambriaz.ttf"))
except Exception:
    import matplotlib
    D = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    pdfmetrics.registerFont(TTFont("Cam", str(D / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("Cam-B", str(D / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFont(TTFont("Cam-I", str(D / "DejaVuSans-Oblique.ttf")))
    pdfmetrics.registerFont(TTFont("Cam-BI", str(D / "DejaVuSans-BoldOblique.ttf")))
pdfmetrics.registerFontFamily("Cam", normal="Cam", bold="Cam-B", italic="Cam-I", boldItalic="Cam-BI")
FUENTE, NEGRITA = "Cam", "Cam-B"

GRANATE = colors.HexColor("#800020")
ANCHO = letter[0] - 5 * cm

base = ParagraphStyle("base", fontName=FUENTE, fontSize=10.8, leading=15, alignment=TA_JUSTIFY, spaceAfter=6)
h1 = ParagraphStyle("h1", fontName=NEGRITA, fontSize=15, leading=19, textColor=GRANATE, spaceBefore=14, spaceAfter=7,
                    keepWithNext=1)
h2 = ParagraphStyle("h2", fontName=NEGRITA, fontSize=12, leading=15, spaceBefore=9, spaceAfter=4, keepWithNext=1)
pie_fig = ParagraphStyle("pie", fontName=FUENTE, fontSize=9, leading=11.5, textColor=colors.HexColor("#444444"),
                         alignment=TA_CENTER, spaceAfter=8)
vineta = ParagraphStyle("vin", parent=base, leftIndent=14, firstLineIndent=-10, spaceAfter=3)
celda = ParagraphStyle("celda", fontName=FUENTE, fontSize=9.4, leading=11.6)
celda_b = ParagraphStyle("celdab", parent=celda, fontName=NEGRITA, textColor=colors.white)
caja_st = ParagraphStyle("caja", parent=base, spaceAfter=0)

story = []
n_fig = [0]
n_tab = [0]


def P(t):
    story.append(Paragraph(t, base))


def H1(t):
    story.append(Paragraph(t, h1))


def H2(t):
    story.append(Paragraph(t, h2))


def V(items):
    for t in items:
        story.append(Paragraph("•&nbsp;&nbsp;" + t, vineta))


def figura(nombre, titulo, ancho=ANCHO, fuente="Elaboración propia con datos del BCCh."):
    from PIL import Image as PILImage
    w, h = PILImage.open(FIG / nombre).size
    n_fig[0] += 1
    story.append(KeepTogether([Image(str(FIG / nombre), width=ancho, height=ancho * h / w),
                               Paragraph(f"<b>Figura {n_fig[0]}.</b> {titulo} Fuente: {fuente}", pie_fig)]))


def tabla(filas, anchos, titulo, resaltar=None):
    n_tab[0] += 1
    datos = [[Paragraph(str(x), celda_b if i == 0 else celda) for x in fila] for i, fila in enumerate(filas)]
    t = Table(datos, colWidths=anchos, hAlign="CENTER", repeatRows=1)
    estilo = [("BACKGROUND", (0, 0), (-1, 0), GRANATE),
              ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f5eef0")]),
              ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cfc2c6")),
              ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
              ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    for r in (resaltar or []):
        estilo.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#fde9b8")))
    t.setStyle(TableStyle(estilo))
    story.append(KeepTogether([Paragraph(f"<b>Tabla {n_tab[0]}.</b> {titulo}", pie_fig), t, Spacer(1, 8)]))


def caja(texto):
    t = Table([[Paragraph(texto, caja_st)]], colWidths=[ANCHO])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f7f2f3")),
                           ("LINEBEFORE", (0, 0), (0, -1), 3, GRANATE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    story.append(Spacer(1, 4)); story.append(t); story.append(Spacer(1, 8))


MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def mes_es(fecha):
    """Mes abreviado en español (ej. oct-2026), sin depender del idioma del sistema."""
    return f"{MESES[fecha.month - 1]}-{fecha.year}"


def num(x, d=2):
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ------------------------------------------------------------------ datos de resultados
met = pd.read_csv(RES / "metricas_oos.csv", index_col=0)
etapas = pd.read_csv(RES / "r2oos_por_etapa.csv", index_col=0)
hor = pd.read_csv(RES / "sarima_por_horizonte.csv", index_col=0)
proy = pd.read_csv(RES / "proyeccion_12m.csv", index_col=0, parse_dates=True)

# ================================================================== PORTADA
story.append(Spacer(1, 2.2 * cm))
for t, tam in [("Universidad Diego Portales", 15), ("Escuela de Ingeniería Comercial", 12),
               ("Ciencia de Datos para Economía (ICO09425)", 12)]:
    story.append(Paragraph(t, ParagraphStyle("p", fontName=NEGRITA if tam > 12 else FUENTE, fontSize=tam,
                                             leading=tam + 5, alignment=TA_CENTER)))
story.append(Spacer(1, 2.4 * cm))
story.append(Paragraph("Monitor de Coyuntura y Proyección del IMACEC", ParagraphStyle(
    "t", fontName=NEGRITA, fontSize=23, leading=29, alignment=TA_CENTER, textColor=GRANATE)))
story.append(Spacer(1, 0.4 * cm))
story.append(Paragraph("Informe final · Hito 3", ParagraphStyle("st", fontName=FUENTE, fontSize=14, leading=18,
                                                                 alignment=TA_CENTER)))
story.append(Spacer(1, 0.6 * cm))
story.append(Paragraph("<i>¿Cuál es nuestra proyección para la variación interanual del IMACEC durante los próximos "
                       "12 meses, en qué evidencia y modelos se sustenta, y cuáles son los principales riesgos del "
                       "escenario?</i>", ParagraphStyle("q", fontName=FUENTE, fontSize=11.5, leading=16,
                                                        alignment=TA_CENTER, leftIndent=30, rightIndent=30)))
story.append(Spacer(1, 3 * cm))
for t in ["<b>Integrantes:</b> Matías Pinto, Matías Araya, Vicente Fuentes Martínez e Ignacio Montero",
          "<b>Profesor:</b> Luis Cuevas Parra",
          "<b>Repositorio:</b> github.com/vicentefuentesm/proyecto-imacec (versión final: tag hito-3)",
          "<b>Datos:</b> API del Banco Central de Chile, fecha de corte 31 de octubre de 2026"]:
    story.append(Paragraph(t, ParagraphStyle("d", fontName=FUENTE, fontSize=11, leading=17, alignment=TA_CENTER)))
story.append(PageBreak())

# ================================================================== 1. RESUMEN EJECUTIVO
H1("1. Resumen ejecutivo")
prom = proy["aa_sarima"].mean()
caja(f"<b>Pregunta.</b> ¿Qué crecimiento interanual tendrá el IMACEC en los próximos 12 meses (octubre 2026 a "
     f"septiembre 2027), en qué evidencia se apoya y qué riesgos enfrenta?<br/><br/>"
     f"<b>Hallazgo principal.</b> La actividad está <b>estancada</b>: el IMACEC creció −0,06 % a/a en septiembre de "
     f"2026 y promedia −0,5 % en lo que va del año, con siete de nueve meses negativos. La caída se explica por la "
     f"<b>minería</b> (−14 % a/a en septiembre), mientras la economía no minera crece poco (+2,1 %). El contexto es "
     f"débil: desempleo de 9,9 %, inflación de 4,7 % (sobre el rango meta), expectativas empresariales pesimistas "
     f"(IMCE 46,7) y petróleo sobre 120 USD el barril.<br/><br/>"
     f"<b>Pronóstico.</b> El SARIMA(2,1,0)×(0,1,1)<sub>12</sub> sobre el log del IMACEC es el <b>único modelo que le "
     f"gana al benchmark ingenuo</b> fuera de muestra (R²<sub>oos</sub> de +5,4 % a un mes y cerca de +45 % entre 3 y "
     f"12 meses). Proyectamos que 2026 cierre con una caída de <b>0,5 %</b> y una recuperación lenta durante 2027: "
     f"<b>+{num(prom, 1)} % a/a en promedio</b> en los próximos 12 meses, con un intervalo de 80 % amplio "
     f"(a 12 meses, de −6 % a +9 %).<br/><br/>"
     f"<b>Riesgos.</b> Predominan los riesgos a la baja (shock del petróleo, inflación sobre la meta que impide bajar "
     f"la TPM, desempleo al alza). El principal riesgo al alza es un rebote de la producción minera con el cobre en "
     f"máximos históricos.")

# ================================================================== 2. INTRODUCCIÓN
H1("2. Introducción y motivación")
P("El IMACEC (Índice Mensual de Actividad Económica) es el indicador que usa el Banco Central de Chile para seguir mes "
  "a mes la evolución del PIB. Anticipar su trayectoria importa para la política monetaria (la TPM responde a la "
  "brecha de actividad y a la inflación), para el presupuesto fiscal (los ingresos tributarios dependen del ciclo) y "
  "para las empresas que planifican producción, inversión y contratación.")
P("Asumimos el rol del área de estudios de una institución que debe entregar a su comité dos productos: un "
  "<b>monitor de coyuntura</b> que se actualiza automáticamente desde las fuentes oficiales y una <b>proyección "
  "fundamentada</b> de la variación interanual del IMACEC, evaluada fuera de muestra contra un benchmark ingenuo. "
  "Siguiendo el portafolio del curso, el análisis incluye la tasa de política monetaria y la inflación como variables "
  "explicativas y de contexto, para conectar la actividad con la política monetaria.")

# ================================================================== 3. DATOS Y PIPELINE
H1("3. Datos y pipeline")
P("Usamos <b>12 series</b> de la Base de Datos Estadísticos del Banco Central de Chile, descargadas de forma "
  "programática desde su API (SieteRestWS) entre enero de 2010 y la fecha de corte del 31 de octubre de 2026. Fijar "
  "la fecha de corte (<font name='Courier'>python src/carga_db.py --hasta 2026-10-31</font>) hace que la base sea "
  "reproducible y es la primera defensa contra el sesgo de anticipación.")
tabla([["Tema", "Serie (código BCCh)", "Frecuencia", "Uso"],
       ["Actividad", "IMACEC Total (F032.IMC.IND.Z.Z.EP18.Z.Z.0.M)", "Mensual", "Variable objetivo"],
       ["Actividad", "IMACEC Minero y No Minero", "Mensual", "Composición"],
       ["Actividad", "Comercio al por menor (F034.VCC.IND.INE.2018.0.M)", "Mensual", "Demanda interna"],
       ["Actividad", "IMCE (G089.IME.IND.A0.M)", "Mensual", "Expectativas (adelantado)"],
       ["Precios", "IPC, variación mensual (F074.IPC.VAR.Z.Z.C.M)", "Mensual", "Inflación 12 meses"],
       ["Mercado laboral", "Desocupación SA (F049.DES.TAS.INE.10.M)", "Mensual", "Ciclo e ingreso"],
       ["Política monetaria", "TPM (F022.TPM.TIN.D001.NO.Z.D)", "Diaria → mensual", "Explicativa"],
       ["Sector externo", "Dólar observado (F073.TCO.PRE.Z.D)", "Diaria → mensual", "Explicativa"],
       ["Internacional", "Cobre BML, petróleo Brent, EPU Chile", "Mensual", "Explicativas"]],
      [2.8 * cm, 7.4 * cm, 2.8 * cm, 3.6 * cm], "Series del proyecto.")
P("<b>Almacenamiento y SQL.</b> Las series se cargan en una base SQLite con tres tablas relacionadas: <i>temas</i> "
  "(clasificación), <i>series</i> (catálogo con fuente, frecuencia y unidad) y <i>observaciones</i> (una fila por "
  "serie y fecha, con llave primaria compuesta). Sobre ella construimos las vistas del análisis "
  "(<font name='Courier'>sql/04_vistas_analisis.sql</font>): <i>vista_mensual</i> une las tablas con JOIN y lleva la "
  "TPM y el dólar a promedios mensuales con GROUP BY, y <i>vista_imacec</i> calcula con funciones de ventana "
  "(<font name='Courier'>LAG(valor, 12) OVER (PARTITION BY ... ORDER BY mes)</font>) la variación interanual del "
  "IMACEC y de sus componentes, y su promedio móvil de 3 meses. Los notebooks y el dashboard leen desde esas vistas: "
  "ningún dato se edita a mano.")
P("<b>Transformaciones.</b> La variable objetivo es la variación a/a del IMACEC, que compara cada mes con el mismo "
  "mes del año anterior y elimina casi por completo el efecto calendario. La inflación de 12 meses se obtiene "
  "acumulando las variaciones mensuales del IPC. Los precios y el dólar entran como variación a/a, la TPM y el "
  "desempleo como cambio en 12 meses (puntos porcentuales) y el IMCE en nivel (índice de difusión con 50 = neutral). "
  "Para el diagnóstico también usamos la serie desestacionalizada (STL) y la TPM <b>real</b> ex post (TPM menos "
  "inflación de 12 meses). La desocupación parte en marzo de 2010 y la EPU llega hasta agosto de 2026; ninguna serie "
  "tuvo datos faltantes en medio de la muestra, por lo que no fue necesario rellenar valores.")

# ================================================================== 4. DIAGNÓSTICO
H1("4. Diagnóstico de coyuntura")
figura("01_imacec_nivel_aa.png", "IMACEC en nivel y variación interanual con su promedio móvil de 3 meses (SQL).")
P("Entre 2011 y 2019 el IMACEC creció en promedio <b>3,1 % a/a</b>. Después del shock de la pandemia (caída de −16 % en "
  "mayo de 2020 y rebote de +20 % en junio de 2021), la economía volvió a crecer, pero más lento: 1,9 % en promedio "
  "entre 2022 y 2024 y 2,5 % en 2025. En <b>2026</b> la variación interanual promedia <b>−0,5 %</b> y siete de los "
  "nueve meses son negativos; el último dato, septiembre, es −0,06 %.")
figura("03_minero_no_minero.png", "Variación interanual del IMACEC minero, no minero y total.", ancho=ANCHO * 0.92)
P("La descomposición muestra de dónde viene la debilidad: el <b>IMACEC minero</b> cae entre −11 % y −19 % a/a entre "
  "julio y septiembre de 2026 (problema de producción, no de precio: el cobre está en máximos), mientras el "
  "<b>no minero</b>, cerca del 90 % de la economía, sigue creciendo pero poco (+1,4 % en agosto y +2,1 % en "
  "septiembre). La serie desestacionalizada con STL confirma un IMACEC plano o levemente a la baja desde fines de 2025 "
  "(−0,45 % en seis meses).")
figura("04_contexto.png", "Indicadores de contexto desde 2018 (último dato marcado).", ancho=ANCHO * 0.95)
tabla([["Indicador", "Último dato", "Promedio 2011-2019", "Lectura"],
       ["Inflación 12 meses (%)", "4,69 (oct)", "3,10", "Sobre el rango meta 2–4 %"],
       ["TPM nominal (%)", "4,50", "3,63", "Sin cambios; poco espacio para bajarla"],
       ["TPM real ex post (%)", "−0,19", "0,53", "Ya no es contractiva"],
       ["Desempleo (%)", "9,86", "6,79", "Mercado laboral débil y al alza"],
       ["IMCE (índice)", "46,7", "50,3", "Pesimismo empresarial (< 50)"],
       ["Cobre (USD/lb)", "6,59", "3,02", "Máximos: favorece a la minería"],
       ["Brent (USD/barril)", "123,9", "79,6", "Shock de costos e inflación"],
       ["Dólar (CLP/USD)", "982", "596", "Depreciación: encarece importaciones"],
       ["EPU (índice)", "196,8 (ago)", "126,5", "Incertidumbre alta, aunque bajo los máximos de 2025"]],
      [4.2 * cm, 2.6 * cm, 3 * cm, 6.8 * cm], "Semáforo de coyuntura: último dato frente a la historia.")
P("<b>Síntesis.</b> La economía chilena está detenida: la minería cae, la economía no minera crece poco, el mercado "
  "laboral se deteriora y las expectativas son pesimistas. A la vez, el shock del petróleo y la depreciación del peso "
  "mantienen la inflación sobre la meta, por lo que el Banco Central no tiene espacio para un estímulo monetario, aunque "
  "la TPM real ya es cercana a cero.")

# ================================================================== 5. RELACIONES
H1("5. Análisis de relaciones")
P("Medimos la correlación entre el IMACEC a/a de hoy y cada predictor de hace <i>k</i> meses, separando 2011–2019 "
  "de 2022–2026 para que la pandemia no domine el resultado (figura siguiente).")
figura("06_correlaciones_rezagos.png", "Correlación entre el IMACEC a/a y cada predictor rezagado k meses, por período.")
V(["<b>Expectativas (IMCE):</b> el indicador adelantado más claro antes de la pandemia (0,66 con un mes de rezago). "
   "Cuando las empresas esperan más demanda, producen, invierten y contratan. Desde 2022 la relación se debilita (0,22).",
   "<b>TPM:</b> antes de 2020 su cambio se correlaciona positivamente con la actividad (0,46) porque el Banco Central "
   "<i>reacciona</i> a una economía fuerte subiendo la tasa (causalidad inversa). En 2022–2026 la relación es negativa "
   "(−0,41 a 3 meses y −0,48 a 6 meses): el ciclo de alzas de 2022–2023 enfrió la actividad con rezago, como predice "
   "el canal del crédito y del consumo.",
   "<b>Inflación y desempleo:</b> desde 2022 la inflación se asocia a menor actividad (−0,2 a −0,3), porque reduce el "
   "ingreso real y mantiene alta la TPM. El aumento del desempleo coincide con menor actividad en ambos períodos "
   "(−0,50 y −0,45): es el canal ingreso–consumo.",
   "<b>Cobre:</b> antes de 2020 anticipaba la actividad (0,48 a 12 meses, vía ingresos externos e inversión minera); "
   "desde 2022 esa relación desaparece, coherente con una minería limitada por la producción y no por el precio."])
P("Las relaciones son económicamente razonables, pero <b>inestables en el tiempo</b> y no prueban causalidad. Esto "
  "anticipa que los modelos con muchas variables explicativas pueden tener dificultades para pronosticar mejor que un "
  "buen modelo de series de tiempo.")

# ================================================================== 6. METODOLOGÍA
H1("6. Metodología de pronóstico")
H2("6.1 Estacionariedad y transformaciones")
P("Según el test ADF, el logaritmo del IMACEC <b>no es estacionario</b> (p = 0,64), mientras su variación a/a sí lo es "
  "(p = 0,003). Por eso los modelos con variables explicativas pronostican la variación a/a, y el SARIMA modela el "
  "log del nivel con una diferencia regular y una estacional (d = 1, D = 1). Entre los predictores, la inflación de "
  "12 meses (p = 0,24) y las variaciones del Brent y del dólar (p ≈ 0,07) son muy persistentes en esta muestra corta; "
  "las mantenemos porque el portafolio exige incluir la inflación y porque entran rezagadas en modelos regularizados "
  "(Anexo A).")
H2("6.2 Información disponible y partición")
P("Todos los predictores entran con <b>un mes de rezago</b>: el IMACEC de un mes se publica al inicio del segundo mes "
  "siguiente y, cuando se conoce el de <i>t</i>−1, ya están publicados todos los demás datos de <i>t</i>−1. La muestra "
  "de modelación va de septiembre de 2011 a septiembre de 2026 y se divide <b>cronológicamente</b>: entrenamiento "
  "inicial de septiembre de 2011 a diciembre de 2018 (88 meses) y evaluación fuera de muestra de enero de 2019 a "
  "septiembre de 2026 (93 meses), que incluye un año normal, la pandemia y la desaceleración reciente.")
H2("6.3 Modelos")
tabla([["Modelo", "Especificación", "Decisión"],
       ["Ingenuo (benchmark)", "Pronóstico = último a/a observado (caminata aleatoria)", "Referencia principal"],
       ["Media histórica", "Promedio de los a/a del entrenamiento", "Segundo benchmark"],
       ["AR(p)", "a/a sobre sus rezagos 1 a p", "p ∈ {1,…,6} por AIC en cada reestimación"],
       ["SARIMA", "(2,1,0)×(0,1,1)<sub>12</sub> sobre el log del IMACEC", "Orden por AIC (12 candidatos) con el entrenamiento"],
       ["Lasso", "10 predictores: rezago 1 de cada serie, estandarizados", "λ por LassoCV con TimeSeriesSplit(5) cada año"],
       ["Random Forest", "Mismos 10 predictores, 500 árboles", "max_features y min_samples_leaf por GridSearchCV"]],
      [3.4 * cm, 6.8 * cm, 6.4 * cm], "Modelos estimados.")
P("<b>Rezagos.</b> Comparamos modelos lineales con 1 a 6 rezagos de las 10 series sobre la misma muestra de "
  "entrenamiento. El AIC elige 6 rezagos (60 predictores para 88 meses, menos de 1,5 meses por parámetro) y el BIC "
  "elige <b>1 rezago</b> (10 predictores, 8 meses por parámetro). Usamos el criterio del BIC: con pocos datos, un "
  "conjunto pequeño elegido antes de estimar pronostica mejor, como vimos en el curso al comparar el camino "
  "econométrico con el de ciencia de datos.")
P("<b>SARIMA.</b> Partimos del modelo aerolínea (0,1,1)×(0,1,1)<sub>12</sub> y comparamos 12 combinaciones por AIC. "
  "Gana el (2,1,0)×(0,1,1)<sub>12</sub>: sus tres parámetros son significativos y el test de Ljung-Box no detecta "
  "autocorrelación en los residuos (p = 0,94 con 6 rezagos y 0,96 con 12).")
P("<b>Sin sesgo de anticipación.</b> Los hiperparámetros se eligen solo con el entrenamiento, dentro de un "
  "<font name='Courier'>Pipeline</font> (la estandarización se calcula en cada partición) y con "
  "<font name='Courier'>TimeSeriesSplit</font>, que siempre valida con meses posteriores a los de entrenamiento. "
  "El Random Forest elige max_features = 1,0 y min_samples_leaf = 5 (RMSE de validación de 1,77 pp). No usamos el "
  "error <i>out-of-bag</i> porque no respeta el orden del tiempo.")
P("<b>Esquema walk-forward.</b> Desde enero de 2019 pronosticamos cada mes con ventana expansiva y reestimación "
  "anual. El SARIMA reestima sus parámetros cada enero y durante el año incorpora los datos nuevos sin reestimar. "
  "Las métricas son el RMSE, el MAE y el R²<sub>oos</sub> = 1 − MSE<sub>modelo</sub>/MSE<sub>ingenuo</sub> "
  "(Campbell y Thompson, 2008), siempre sobre los mismos meses para todos los modelos.")

# ================================================================== 7. RESULTADOS
H1("7. Resultados y evaluación fuera de muestra")
orden = ["Ingenuo", "SARIMA", "AR(p)", "Lasso", "Random Forest", "Media histórica"]
filas = [["Modelo", "RMSE (pp)", "MAE (pp)", "R² OOS vs. ingenuo"]]
for m in orden:
    r = met.loc[m]
    filas.append([("<b>" + m + "</b>") if m == "SARIMA" else m, num(r["RMSE (pp)"]), num(r["MAE (pp)"]),
                  num(r["R² OOS vs. ingenuo (%)"], 1) + " %"])
tabla(filas, [5 * cm, 3.3 * cm, 3.3 * cm, 4 * cm],
      "Evaluación fuera de muestra un mes adelante, enero 2019 – septiembre 2026 (93 meses).", resaltar=[2])
filas = [["Modelo", "2019", "2020-2021 (pandemia)", "2022-2026", "Total sin 2020-2021"]]
for m in ["SARIMA", "AR(p)", "Lasso", "Random Forest", "Media histórica"]:
    filas.append([m] + [num(etapas.loc[m, c], 1) + " %" for c in etapas.columns])
tabla(filas, [3.6 * cm, 2.6 * cm, 3.6 * cm, 2.8 * cm, 3.6 * cm], "R² OOS frente al ingenuo por etapa.", resaltar=[1])
figura("07_pronosticos_oos.png", "Pronósticos un mes adelante frente al IMACEC a/a observado.")
V(["<b>El SARIMA es el único modelo que le gana al ingenuo</b>, en el total (+5,4 %) y en todas las etapas (12 % en "
   "2019, 3,9 % en la pandemia y 5,7 % en 2022–2026). La ganancia es moderada pero consistente: el SARIMA aprovecha la "
   "estructura estacional y de corto plazo del nivel del IMACEC.",
   "<b>El ingenuo es exigente:</b> la variación a/a es muy persistente, así que repetir el último dato ya es un buen "
   "pronóstico a un mes.",
   "<b>Los modelos con variables explicativas no le ganan al ingenuo</b>, ni siquiera sin la pandemia (Lasso −42 %, "
   "Random Forest −20 %). Las relaciones de la sección 5 cambian entre períodos y, con 88 meses de entrenamiento, el "
   "ruido de estimarlas pesa más que la información que aportan. Es un resultado válido y lo reportamos tal cual.",
   "<b>El Random Forest falla mucho en la pandemia</b> (−383 %): un árbol pronostica promedios de meses ya vistos y no "
   "extrapola caídas de −16 % ni rebotes de +20 %.",
   "En Lasso, las variables con más peso (además del propio rezago del IMACEC) son el comercio, el Brent, el IMCE y el "
   "dólar: información con sentido económico, pero que no alcanza para mejorar el pronóstico."])
H2("7.1 Horizontes de 1 a 12 meses")
P("Como la pregunta pide una proyección a 12 meses, evaluamos también el SARIMA a horizontes de 1 a 12 meses desde "
  "cada mes de la evaluación, frente al ingenuo que mantiene el último a/a observado.")
filas = [["Horizonte", "RMSE SARIMA", "RMSE ingenuo", "R² OOS", "Pronósticos"]]
for h in [1, 3, 6, 9, 12]:
    r = hor.loc[h]
    filas.append([f"{h} mes" + ("es" if h > 1 else ""), num(r["RMSE SARIMA"]), num(r["RMSE Ingenuo"]),
                  num(r["R² OOS (%)"], 1) + " %", int(r["Pronósticos"])])
tabla(filas, [3 * cm, 3.2 * cm, 3.2 * cm, 3 * cm, 3 * cm], "SARIMA frente al ingenuo según el horizonte (total 2019-2026).")
P("La ventaja del SARIMA <b>crece con el horizonte</b>: su R²<sub>oos</sub> pasa de 5 % a un mes a cerca de 45 % entre "
  "3 y 12 meses (y hasta 78 % sin la pandemia). Repetir el último dato ignora que la actividad vuelve hacia su ritmo "
  "habitual. Esto respalda usar el SARIMA para la proyección, siempre con intervalos amplios: a 12 meses su RMSE es de "
  "8,2 pp en el total y de 3,2 pp sin la pandemia.")

# ================================================================== 8. PROYECCIÓN Y RIESGOS
H1("8. Proyección y riesgos del escenario")
figura("09_proyeccion.png", "Proyección SARIMA del IMACEC a/a con intervalos de 80 % y 95 % y benchmark ingenuo.")
filas = [["Mes", "SARIMA", "IC 80 %", "IC 95 %", "Ingenuo"]]
for fecha, r in proy.iterrows():
    filas.append([mes_es(fecha), num(r["aa_sarima"]) + " %", f"{num(r['aa_inf80'], 1)} a {num(r['aa_sup80'], 1)}",
                  f"{num(r['aa_inf95'], 1)} a {num(r['aa_sup95'], 1)}", num(r["aa_ingenuo"]) + " %"])
tabla(filas, [2.8 * cm, 2.6 * cm, 3.8 * cm, 3.8 * cm, 2.6 * cm], "Proyección de la variación a/a del IMACEC (%).")
P(f"El SARIMA proyecta que la variación a/a se mantiene <b>cerca de cero hasta fines de 2026</b> (−0,3 % en octubre y "
  f"−1,4 % en diciembre), con lo que <b>2026 cerraría con una caída de 0,5 %</b> en el promedio anual del IMACEC. "
  f"Durante 2027 la actividad se recuperaría gradualmente (entre 0 % y 3 % a/a), en parte por la base de comparación "
  f"baja. El promedio de los 12 meses es <b>+{num(prom, 1)} %</b>, frente al −0,1 % del ingenuo. Los intervalos son "
  f"amplios porque el modelo se estimó con una muestra que incluye la pandemia.")
H2("8.1 Riesgos")
tabla([["Riesgos a la baja", "Riesgos al alza"],
       ["Petróleo sobre 120 USD: encarece transporte y energía y presiona la inflación.",
        "Rebote minero: la producción cae 14 % a/a y el cobre está en máximos (6,6 USD/lb)."],
       ["Inflación de 4,7 %: el Banco Central no puede bajar la TPM; si sigue subiendo, podría subirla.",
        "Si el shock del petróleo es transitorio, la inflación cede y abre espacio a recortes de la TPM."],
       ["Desempleo cerca de 10 %: menos ingreso y consumo.",
        "Base de comparación baja en 2026, que amplifica cualquier recuperación en 2027."],
       ["IMCE pesimista e incertidumbre alta: se posterga la inversión.",
        "Mejora de expectativas: el IMCE fue el mejor indicador adelantado antes de 2020."]],
      [8.3 * cm, 8.3 * cm], "Balance de riesgos.")
P("<b>Balance:</b> los riesgos están <b>sesgados a la baja</b>. El escenario base supone que la minería deja de caer y que "
  "la inflación del petróleo no obliga a endurecer la política monetaria; si alguno de esos supuestos falla, el "
  "crecimiento de los próximos 12 meses estaría más cerca del límite inferior del intervalo.")

# ================================================================== 9. CONCLUSIONES
H1("9. Conclusiones y limitaciones")
P("<b>Qué responde el análisis.</b> Con datos oficiales actualizados por un pipeline reproducible (API → SQL → Python), "
  "concluimos que la actividad chilena está estancada por la caída minera, en un contexto de inflación sobre la meta y "
  "mercado laboral débil. Nuestra proyección es una recuperación lenta, de +0,8 % a/a en promedio en los próximos 12 "
  "meses, con riesgos a la baja. El SARIMA es el único modelo que supera al benchmark ingenuo fuera de muestra, y su "
  "ventaja aumenta con el horizonte.")
P("<b>Qué no responde.</b> Los modelos con variables explicativas no mejoran el pronóstico, así que el análisis no "
  "permite medir cuánto cambiaría la actividad ante un movimiento de la TPM o del petróleo: las correlaciones "
  "describen asociaciones, no efectos causales. La proyección del SARIMA tampoco incorpora los riesgos de la sección 8; "
  "estos se evalúan de forma cualitativa.")
P("<b>Limitaciones.</b>")
V(["Muestra corta (88 meses de entrenamiento) y dominada por la pandemia, que agranda los intervalos.",
   "Usamos datos revisados, no los publicados en su momento (el IMACEC se revisa después de su primera publicación).",
   "Las relaciones entre la actividad y sus predictores cambian entre períodos (cambio de régimen).",
   "Evaluamos un solo esquema (ventana expansiva, reestimación anual)."])
P("<b>Con más tiempo o más datos</b> probaríamos: una variable indicadora para la pandemia en el SARIMA, un SARIMAX con "
  "el IMCE y la TPM rezagados, pronósticos directos a 12 meses con modelos de machine learning, datos en tiempo real "
  "(<i>vintages</i>) y una proyección por componentes (minero y no minero).")

# ================================================================== 10. REFERENCIAS
H1("10. Referencias")
for r in [
    "Banco Central de Chile. Base de Datos Estadísticos (BDE), API SieteRestWS. https://si3.bcentral.cl/Siete",
    "Box, G., Jenkins, G., Reinsel, G. y Ljung, G. (2015). <i>Time Series Analysis: Forecasting and Control</i> (5.ª ed.). Wiley.",
    "Breiman, L. (2001). Random Forests. <i>Machine Learning</i>, 45(1), 5–32.",
    "Campbell, J. y Thompson, S. (2008). Predicting Excess Stock Returns Out of Sample. <i>Review of Financial Studies</i>, 21(4), 1509–1531.",
    "Cleveland, R., Cleveland, W., McRae, J. y Terpenning, I. (1990). STL: A Seasonal-Trend Decomposition Procedure Based on Loess. <i>Journal of Official Statistics</i>, 6(1), 3–73.",
    "Hyndman, R. y Athanasopoulos, G. (2021). <i>Forecasting: Principles and Practice</i> (3.ª ed.). OTexts. https://otexts.com/fpp3/",
    "Medeiros, M., Vasconcelos, G., Veiga, Á. y Zilberman, E. (2021). Forecasting Inflation in a Data-Rich Environment: The Benefits of Machine Learning Methods. <i>Journal of Business &amp; Economic Statistics</i>, 39(1), 98–119.",
    "Tibshirani, R. (1996). Regression Shrinkage and Selection via the Lasso. <i>Journal of the Royal Statistical Society B</i>, 58(1), 267–288.",
    "Cuevas, L. (2026). Cuadernos del curso Ciencia de Datos para Economía (U2-03 a U4-06). Universidad Diego Portales.",
]:
    story.append(Paragraph(r, ParagraphStyle("ref", parent=base, leftIndent=14, firstLineIndent=-14, fontSize=10)))

# ================================================================== ANEXOS
story.append(PageBreak())
H1("Anexos")
H2("Anexo A. Test ADF (muestra 2011-2026)")
tabla([["Serie", "Estadístico ADF", "p-value", "Conclusión al 5 %"],
       ["IMACEC (log nivel)", "−1,27", "0,642", "No estacionaria"], ["IMACEC a/a", "−3,77", "0,003", "Estacionaria"],
       ["IMCE", "−3,36", "0,013", "Estacionaria"], ["TPM (cambio 12m)", "−3,01", "0,034", "Estacionaria"],
       ["Inflación 12m", "−2,10", "0,244", "No estacionaria"], ["Desempleo (cambio 12m)", "−3,29", "0,015", "Estacionaria"],
       ["Cobre a/a", "−2,95", "0,040", "Estacionaria"], ["Brent a/a", "−2,72", "0,070", "No estacionaria (límite)"],
       ["Dólar a/a", "−2,70", "0,075", "No estacionaria (límite)"], ["Comercio a/a", "−4,47", "0,000", "Estacionaria"],
       ["EPU a/a", "−3,63", "0,005", "Estacionaria"]], [5 * cm, 3.4 * cm, 3 * cm, 5.2 * cm], "Resultados del test ADF.")
H2("Anexo B. Elección de rezagos (entrenamiento 2011-2018)")
tabla([["Rezagos por serie", "Predictores", "Meses por parámetro", "AIC", "BIC"],
       ["1", "10", "8,0", "272,5", "<b>299,8</b>"], ["2", "20", "4,2", "278,4", "330,4"], ["3", "30", "2,8", "265,5", "342,3"],
       ["4", "40", "2,1", "263,4", "364,9"], ["5", "50", "1,7", "257,2", "383,6"], ["6", "60", "1,4", "<b>252,2</b>", "403,3"]],
      [3.4 * cm, 2.8 * cm, 3.6 * cm, 3 * cm, 3 * cm], "AIC y BIC de modelos lineales con la misma muestra.")
H2("Anexo C. Hiperparámetros elegidos en cada reestimación")
tabla([["Año", "2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026"],
       ["p del AR (AIC)", "3", "3", "2", "2", "2", "2", "6", "6"],
       ["λ Lasso", "0,010", "0,450", "0,139", "0,043", "0,069", "0,054", "0,054", "0,087"],
       ["Variables Lasso ≠ 0", "10", "2", "8", "7", "6", "7", "7", "7"]],
      [3.6 * cm] + [1.6 * cm] * 8, "Hiperparámetros por año (solo con datos anteriores a cada año).")
H2("Anexo D. Dashboard del monitor de coyuntura")
figura("../../dashboard/dashboard_imacec.png", "Dashboard generado con src/dashboard.py desde la base SQL.")
H2("Anexo E. Reproducibilidad")
P("El repositorio contiene el pipeline completo. Desde cero: <font name='Courier'>pip install -r requirements.txt</font>; "
  "crear <font name='Courier'>.env</font> con las credenciales del BCCh; <font name='Courier'>python src/carga_db.py "
  "--hasta 2026-10-31</font>; ejecutar los notebooks <font name='Courier'>01_coyuntura_y_relaciones</font> y "
  "<font name='Courier'>02_modelos_y_pronostico</font>; <font name='Courier'>python src/dashboard.py</font>; y "
  "<font name='Courier'>python reports/generar_informe.py</font>. Las cifras de este informe se leen de "
  "<font name='Courier'>reports/resultados/</font>, que generan los notebooks.")


def pie(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setFont(FUENTE, 8.5)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(2.5 * cm, 1.3 * cm, "Monitor de Coyuntura y Proyección del IMACEC · Hito 3 · ICO09425")
    canvas.drawRightString(letter[0] - 2.5 * cm, 1.3 * cm, f"{doc.page}")
    canvas.restoreState()


SALIDA.parent.mkdir(exist_ok=True)
doc = SimpleDocTemplate(str(SALIDA), pagesize=letter, leftMargin=2.5 * cm, rightMargin=2.5 * cm,
                        topMargin=2.2 * cm, bottomMargin=2.2 * cm, title="Monitor de Coyuntura y Proyección del IMACEC",
                        author="Matías Pinto, Matías Araya, Vicente Fuentes Martínez, Ignacio Montero")
doc.build(story, onFirstPage=pie, onLaterPages=pie)
print(f"[OK] Informe guardado en {SALIDA}")
