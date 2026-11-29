"""
Genera la presentación del Hito 3 (docs/Presentacion_Hito3_IMACEC.pptx).

Usa las figuras de reports/figuras, el dashboard de dashboard/ y las tablas de
reports/resultados, para que las cifras coincidan con el código.

Uso (desde la raíz, después de los notebooks y del dashboard):
    python reports/generar_presentacion.py
"""
from pathlib import Path

import pandas as pd
from PIL import Image as PILImage
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

RAIZ = Path(__file__).resolve().parents[1]
FIG = RAIZ / "reports" / "figuras"
RES = RAIZ / "reports" / "resultados"
SALIDA = RAIZ / "docs" / "Presentacion_Hito3_IMACEC.pptx"

GRANATE = RGBColor(0x80, 0x00, 0x20)
GRIS = RGBColor(0x55, 0x55, 0x55)
NEGRO = RGBColor(0x22, 0x22, 0x22)
CLARO = RGBColor(0xF6, 0xEE, 0xF0)
VERDE = RGBColor(0x2C, 0xA0, 0x2C)
ROJO = RGBColor(0xD6, 0x27, 0x28)

met = pd.read_csv(RES / "metricas_oos.csv", index_col=0)
etapas = pd.read_csv(RES / "r2oos_por_etapa.csv", index_col=0)
hor = pd.read_csv(RES / "sarima_por_horizonte.csv", index_col=0)
proy = pd.read_csv(RES / "proyeccion_12m.csv", index_col=0, parse_dates=True)
PROM = proy["aa_sarima"].mean()

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
VACIO = prs.slide_layouts[6]
W, H = prs.slide_width, prs.slide_height


MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def mes_es(fecha):
    """Mes abreviado en español (ej. oct-2026), sin depender del idioma del sistema."""
    return f"{MESES[fecha.month - 1]}-{fecha.year}"


def num(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def texto(slide, x, y, w, h, contenido, tam=18, color=NEGRO, negrita=False, alinear=PP_ALIGN.LEFT, ancla=MSO_ANCHOR.TOP):
    """contenido: str o lista de (texto, dict de formato) por párrafo."""
    caja = slide.shapes.add_textbox(x, y, w, h)
    tf = caja.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = ancla
    parrafos = contenido if isinstance(contenido, list) else [contenido]
    for i, p in enumerate(parrafos):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment = alinear
        if isinstance(p, tuple):
            t, fmt = p
        else:
            t, fmt = p, {}
        run = par.add_run()
        run.text = t
        run.font.size = Pt(fmt.get("tam", tam))
        run.font.bold = fmt.get("negrita", negrita)
        run.font.color.rgb = fmt.get("color", color)
        run.font.name = "Calibri"
        par.space_after = Pt(fmt.get("espacio", 8))
    return caja


def vinetas(slide, x, y, w, h, items, tam=17):
    return texto(slide, x, y, w, h, [("•  " + t if not t.startswith("  ") else t, {"tam": tam}) for t in items], tam=tam)


def nueva(titulo, subtitulo=None, notas=""):
    s = prs.slides.add_slide(VACIO)
    barra = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.22), H)
    barra.fill.solid(); barra.fill.fore_color.rgb = GRANATE; barra.line.fill.background()
    texto(s, Inches(0.55), Inches(0.3), Inches(12.3), Inches(0.9), titulo, tam=28, color=GRANATE, negrita=True)
    if subtitulo:
        texto(s, Inches(0.55), Inches(1.05), Inches(12.3), Inches(0.5), subtitulo, tam=16, color=GRIS)
    texto(s, Inches(0.55), Inches(7.05), Inches(10), Inches(0.35),
          "Monitor de Coyuntura IMACEC · Hito 3 · Ciencia de Datos para Economía (ICO09425)", tam=10, color=GRIS)
    texto(s, Inches(12.2), Inches(7.05), Inches(0.9), Inches(0.35), str(len(prs.slides._sldIdLst)), tam=10, color=GRIS,
          alinear=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notas
    return s


def imagen(slide, nombre, x, y, ancho=None, alto=None):
    ruta = nombre if isinstance(nombre, Path) else FIG / nombre
    w, h = PILImage.open(ruta).size
    if ancho is not None and alto is not None:
        # encajar dentro de la caja sin deformar
        if ancho / alto > w / h:
            ancho = None
        else:
            alto = None
    if ancho is not None:
        return slide.shapes.add_picture(str(ruta), x, y, width=ancho)
    return slide.shapes.add_picture(str(ruta), x, y, height=alto)


def tarjeta(slide, x, y, w, h, cifra, etiqueta, color=GRANATE):
    c = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, h)
    c.fill.solid(); c.fill.fore_color.rgb = CLARO; c.line.color.rgb = color
    c.adjustments[0] = 0.08
    texto(slide, x, y + Inches(0.15), w, Inches(0.9), cifra, tam=34, color=color, negrita=True, alinear=PP_ALIGN.CENTER)
    texto(slide, x + Inches(0.15), y + Inches(1.05), w - Inches(0.3), h - Inches(1.1), etiqueta, tam=14, color=NEGRO,
          alinear=PP_ALIGN.CENTER)


def tabla_ppt(slide, filas, x, y, anchos, tam=14, resaltar=None):
    t = slide.shapes.add_table(len(filas), len(filas[0]), x, y, sum(anchos, Inches(0)), Inches(0.4) * len(filas)).table
    for j, a in enumerate(anchos):
        t.columns[j].width = a
    for i, fila in enumerate(filas):
        for j, v in enumerate(fila):
            cel = t.cell(i, j)
            cel.text = str(v)
            p = cel.text_frame.paragraphs[0]
            p.font.size = Pt(tam); p.font.name = "Calibri"
            p.font.bold = (i == 0) or (resaltar is not None and i in resaltar)
            p.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) if i == 0 else NEGRO
            cel.fill.solid()
            cel.fill.fore_color.rgb = GRANATE if i == 0 else (RGBColor(0xFD, 0xE9, 0xB8) if resaltar and i in resaltar
                                                              else (CLARO if i % 2 == 0 else RGBColor(0xFF, 0xFF, 0xFF)))
    return t


# ============================================================ 1. PORTADA
s = prs.slides.add_slide(VACIO)
fondo = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
fondo.fill.solid(); fondo.fill.fore_color.rgb = GRANATE; fondo.line.fill.background()
texto(s, Inches(0.9), Inches(1.4), Inches(11.5), Inches(1.2), "¿Hacia dónde va la actividad?",
      tam=44, color=RGBColor(0xFF, 0xFF, 0xFF), negrita=True)
texto(s, Inches(0.9), Inches(2.5), Inches(11.5), Inches(1.4),
      "Monitor de coyuntura y proyección del IMACEC a 12 meses", tam=26, color=RGBColor(0xFF, 0xDD, 0xE4))
texto(s, Inches(0.9), Inches(4.2), Inches(11.5), Inches(1.6),
      [("Matías Pinto · Matías Araya · Vicente Fuentes Martínez · Ignacio Montero", {"tam": 20, "color": RGBColor(0xFF, 0xFF, 0xFF)}),
       ("Ciencia de Datos para Economía (ICO09425) · Universidad Diego Portales · Prof. Luis Cuevas Parra",
        {"tam": 16, "color": RGBColor(0xFF, 0xDD, 0xE4)}),
       ("Datos: API del Banco Central de Chile, corte al 31 de octubre de 2026", {"tam": 16, "color": RGBColor(0xFF, 0xDD, 0xE4)})])
s.notes_slide.notes_text_frame.text = ("[Matías Pinto] Presentamos al comité nuestra lectura de la actividad y la "
                                       "proyección del IMACEC para los próximos 12 meses.")

# ============================================================ 2. MENSAJE PRINCIPAL
s = nueva("La economía está detenida y la recuperación será lenta",
          "Respuesta a la pregunta: proyección, evidencia y riesgos en una lámina",
          "[Matías Pinto] Partimos por la conclusión. Tres cifras: el último dato, nuestra proyección y la evidencia de "
          "que el modelo funciona. El resto de la presentación explica de dónde salen.")
aa_ult = -0.06
tarjeta(s, Inches(0.7), Inches(1.8), Inches(3.8), Inches(2.4), "−0,1 %", "IMACEC a/a en septiembre 2026\n(−0,5 % promedio en 2026)", ROJO)
tarjeta(s, Inches(4.75), Inches(1.8), Inches(3.8), Inches(2.4), f"+{num(PROM)} %", "Proyección promedio a/a\noct-2026 a sep-2027 (SARIMA)")
tarjeta(s, Inches(8.8), Inches(1.8), Inches(3.8), Inches(2.4), "+5 % / +45 %",
        "Menos error que el ingenuo\na 1 mes / entre 3 y 12 meses", VERDE)
vinetas(s, Inches(0.7), Inches(4.55), Inches(12), Inches(2.4), [
    "La caída viene de la minería (−14 % a/a); la economía no minera crece poco (+2,1 %).",
    "Contexto débil: desempleo 9,9 %, inflación 4,7 % sobre la meta, IMCE pesimista y petróleo sobre 120 USD.",
    "Riesgos sesgados a la baja: el Banco Central no tiene espacio para estimular la actividad.",
], tam=18)

# ============================================================ 3. PIPELINE
s = nueva("Un monitor que se actualiza solo: de la API a la decisión",
          "12 series del Banco Central de Chile, 2010-2026, en una base SQL relacional",
          "[Matías Pinto] Todo es reproducible: un comando descarga las series desde la API, las carga en SQLite y los "
          "notebooks y el dashboard leen desde vistas SQL con JOIN, GROUP BY y funciones de ventana.")
pasos = [("API BCCh", "12 series\nextraccion.py"), ("Base SQL", "3 tablas + vistas\nJOIN · GROUP BY · LAG"),
         ("Python", "Coyuntura y\n6 modelos"), ("Dashboard", "dashboard.py\n(reemplaza Power BI)"),
         ("Decisión", "Informe y\npresentación")]
for i, (t1, t2) in enumerate(pasos):
    x = Inches(0.7 + i * 2.5)
    c = s.shapes.add_shape(MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON, x, Inches(1.9), Inches(2.45), Inches(1.3))
    c.fill.solid(); c.fill.fore_color.rgb = GRANATE if i in (1, 3) else RGBColor(0xA8, 0x3A, 0x52); c.line.fill.background()
    texto(s, x + Inches(0.3), Inches(2.05), Inches(1.9), Inches(1), t1, tam=19, color=RGBColor(0xFF, 0xFF, 0xFF),
          negrita=True, alinear=PP_ALIGN.CENTER, ancla=MSO_ANCHOR.MIDDLE)
    texto(s, x, Inches(3.35), Inches(2.45), Inches(1), t2, tam=14, color=GRIS, alinear=PP_ALIGN.CENTER)
tabla_ppt(s, [["Tema", "Series"],
              ["Actividad", "IMACEC total (objetivo), minero, no minero, comercio, IMCE"],
              ["Precios y política monetaria", "IPC (inflación 12 meses), TPM"],
              ["Mercado laboral", "Tasa de desocupación"],
              ["Externo e internacional", "Dólar, cobre, Brent, incertidumbre (EPU)"]],
          Inches(1.6), Inches(4.45), [Inches(3.4), Inches(6.8)], tam=14)

# ============================================================ 4. DIAGNÓSTICO
s = nueva("La actividad lleva un año sin crecer", "IMACEC: variación interanual y promedio móvil de 3 meses calculado en SQL",
          "[Matías Pinto] Antes de la pandemia el IMACEC crecía 3,1 % al año. Desde 2022 crece menos de 2 % y en 2026 "
          "siete de nueve meses son negativos. El promedio móvil confirma que no es un mes aislado.")
imagen(s, "01_imacec_nivel_aa.png", Inches(0.6), Inches(1.55), ancho=Inches(8.2), alto=Inches(5.3))
tabla_ppt(s, [["Período", "a/a promedio"], ["2011-2019", "3,1 %"], ["2022-2024", "1,9 %"], ["2025", "2,5 %"],
              ["2026 (ene-sep)", "−0,5 %"]], Inches(9.1), Inches(1.9), [Inches(2.2), Inches(1.7)], tam=15, resaltar=[4])
vinetas(s, Inches(9.1), Inches(4.3), Inches(3.9), Inches(2.5),
        ["7 de 9 meses negativos en 2026", "Serie desestacionalizada (STL) plana: −0,45 % en 6 meses"], tam=15)

# ============================================================ 5. MINERÍA
s = nueva("La caída es minera: el resto de la economía crece, pero poco", "Variación a/a del IMACEC minero, no minero y total",
          "[Matías Araya] La desagregación muestra que el problema es la producción minera, que cae hasta 19 % a/a, "
          "aunque el cobre está en máximos. El no minero, 90 % de la economía, crece entre 1 y 2 %: no está en recesión, "
          "pero no compensa.")
imagen(s, "03_minero_no_minero.png", Inches(0.6), Inches(1.6), ancho=Inches(8.4), alto=Inches(4.2))
vinetas(s, Inches(9.2), Inches(1.8), Inches(3.9), Inches(4.8), [
    "Minero: −11 % a −19 % a/a entre julio y septiembre.",
    "Es un problema de producción, no de precio: cobre en 6,6 USD/lb.",
    "No minero: +1,4 % (ago) y +2,1 % (sep).",
    "Implicancia: un rebote minero es el principal riesgo al alza."], tam=16)

# ============================================================ 6. CONTEXTO
s = nueva("Un contexto que no ayuda", "Último dato frente al promedio 2011-2019 (series nominales y reales)",
          "[Matías Araya] Inflación sobre la meta por el petróleo y el dólar; por eso el Banco Central mantiene la TPM. "
          "Ojo con la serie real: la TPM real ya es cercana a cero, la política no frena, pero tampoco puede empujar. "
          "Desempleo cerca de 10 % e IMCE bajo 50.")
tabla_ppt(s, [["Indicador", "Último", "2011-2019", "Lectura"],
              ["Inflación 12m", "4,7 %", "3,1 %", "Sobre el rango meta 2-4 %"],
              ["TPM nominal / real", "4,5 % / −0,2 %", "3,6 % / 0,5 %", "Sin espacio para estimular"],
              ["Desempleo", "9,9 %", "6,8 %", "Menos ingreso y consumo"],
              ["IMCE", "46,7", "50,3", "Pesimismo empresarial"],
              ["Brent", "124 USD", "80 USD", "Shock de costos"],
              ["Dólar", "982", "596", "Encarece importaciones"],
              ["Cobre", "6,6 USD/lb", "3,0 USD/lb", "A favor de la minería"]],
          Inches(0.7), Inches(1.7), [Inches(2.8), Inches(2.3), Inches(2.3), Inches(4.6)], tam=16)

# ============================================================ 7. RELACIONES
s = nueva("Las relaciones existen, pero cambian en el tiempo",
          "Correlación del IMACEC a/a con cada predictor rezagado k meses (antes y después de la pandemia)",
          "[Matías Araya] El IMCE era el mejor indicador adelantado antes de 2020. La TPM cambia de signo: antes el Banco "
          "Central reaccionaba a una economía fuerte; después de 2022 las alzas enfriaron la actividad con rezago. "
          "Correlación no es causalidad, y esta inestabilidad explica por qué los modelos con explicativas pronostican peor.")
imagen(s, "06_correlaciones_rezagos.png", Inches(0.5), Inches(1.6), ancho=Inches(12.3), alto=Inches(3.9))
vinetas(s, Inches(0.7), Inches(5.55), Inches(12.3), Inches(1.4), [
    "IMCE: 0,66 con 1 mes antes de 2020 → 0,22 desde 2022.   TPM: +0,46 antes (reacción) → −0,48 a 6 meses desde 2022 (canal del crédito).",
    "Inflación y desempleo: asociados a menor actividad (ingreso real y consumo)."], tam=15)

# ============================================================ 8. METODOLOGÍA
s = nueva("Cómo evaluamos: pronósticos honestos, sin mirar el futuro",
          "Entrenamiento 2011-2018 (88 meses) · Evaluación 2019-2026 (93 meses) · Ventana expansiva, reestimación anual",
          "[Vicente Fuentes] Comparamos seis modelos en los mismos 93 meses. Reglas: predictores rezagados un mes, "
          "partición cronológica, hiperparámetros elegidos solo con el entrenamiento y TimeSeriesSplit. El BIC eligió un "
          "rezago por serie; el AIC habría metido 60 predictores para 88 meses.")
linea = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(2.05), Inches(5.2), Inches(0.5))
linea.fill.solid(); linea.fill.fore_color.rgb = RGBColor(0x1F, 0x77, 0xB4); linea.line.fill.background()
linea2 = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(6.0), Inches(2.05), Inches(6.5), Inches(0.5))
linea2.fill.solid(); linea2.fill.fore_color.rgb = RGBColor(0xFF, 0x7F, 0x0E); linea2.line.fill.background()
texto(s, Inches(0.8), Inches(2.1), Inches(5.2), Inches(0.45), "Entrenamiento 2011-09 a 2018-12", tam=15,
      color=RGBColor(0xFF, 0xFF, 0xFF), negrita=True, alinear=PP_ALIGN.CENTER)
texto(s, Inches(6.0), Inches(2.1), Inches(6.5), Inches(0.45), "Evaluación fuera de muestra 2019-01 a 2026-09", tam=15,
      color=RGBColor(0xFF, 0xFF, 0xFF), negrita=True, alinear=PP_ALIGN.CENTER)
tabla_ppt(s, [["Modelo", "Qué usa", "Hiperparámetros"],
              ["Ingenuo (benchmark)", "Último a/a observado", "—"],
              ["Media histórica", "Promedio de los a/a pasados", "—"],
              ["AR(p)", "Rezagos del a/a", "p por AIC cada año"],
              ["SARIMA(2,1,0)×(0,1,1)12", "Log del IMACEC con estacionalidad", "Orden por AIC (12 candidatos)"],
              ["Lasso", "Rezago 1 de 10 series", "λ con TimeSeriesSplit"],
              ["Random Forest", "Rezago 1 de 10 series", "GridSearchCV temporal"]],
          Inches(0.8), Inches(2.9), [Inches(3.6), Inches(4.4), Inches(3.7)], tam=15, resaltar=[4])

# ============================================================ 9. RESULTADOS OOS
s = nueva("Solo el SARIMA le gana al benchmark ingenuo",
          "Pronóstico un mes adelante, mismos 93 meses para todos los modelos",
          "[Vicente Fuentes] El SARIMA es el único con R² fuera de muestra positivo, en el total y en cada etapa. Los "
          "modelos con variables explicativas pierden: las relaciones cambian y estimarlas agrega ruido. El Random "
          "Forest falla en la pandemia porque un árbol no extrapola. No ganarle al ingenuo con ML es un resultado válido.")
filas = [["Modelo", "RMSE (pp)", "MAE (pp)", "R² OOS", "Sin pandemia"]]
for m in ["Ingenuo", "SARIMA", "AR(p)", "Lasso", "Random Forest", "Media histórica"]:
    filas.append([m, num(met.loc[m, "RMSE (pp)"], 2), num(met.loc[m, "MAE (pp)"], 2),
                  num(met.loc[m, "R² OOS vs. ingenuo (%)"]) + " %", num(etapas.loc[m, "Total sin 2020-2021"]) + " %"])
tabla_ppt(s, filas, Inches(0.7), Inches(1.7), [Inches(2.8), Inches(1.6), Inches(1.6), Inches(1.7), Inches(1.8)], tam=18,
          resaltar=[2])
vinetas(s, Inches(10.45), Inches(1.75), Inches(2.7), Inches(5), [
    "SARIMA gana en 2019 (+12 %), en la pandemia (+4 %) y en 2022-26 (+6 %).",
    "El ingenuo es exigente: el a/a es muy persistente.",
    "Lasso y Random Forest pierden incluso sin la pandemia."], tam=17)

# ============================================================ 10. HORIZONTES
s = nueva("A más meses, la ventaja del SARIMA crece", "Error de pronóstico según el horizonte, 2019-2026",
          "[Vicente Fuentes] La pregunta es a 12 meses, así que evaluamos también horizontes largos. Repetir el último "
          "dato funciona a un mes, pero no a seis o doce. Por eso usamos el SARIMA para la proyección, con intervalos "
          "amplios: a 12 meses el error es de 8 pp en el total y de 3 pp sin la pandemia.")
imagen(s, "08_rmse_horizonte.png", Inches(0.6), Inches(1.6), ancho=Inches(7.6), alto=Inches(5.2))
filas = [["Horizonte", "R² OOS"]] + [[f"{h} mes" + ("es" if h > 1 else ""), num(hor.loc[h, "R² OOS (%)"]) + " %"]
                                      for h in [1, 3, 6, 12]]
tabla_ppt(s, filas, Inches(8.7), Inches(1.9), [Inches(2.1), Inches(1.9)], tam=16)
texto(s, Inches(8.7), Inches(4.3), Inches(4.3), Inches(2), "Repetir el último dato ignora que la actividad vuelve a su "
      "ritmo habitual y el patrón estacional.", tam=16, color=GRIS)

# ============================================================ 11. PROYECCIÓN
s = nueva(f"Proyectamos una recuperación lenta: +{num(PROM)} % en promedio",
          "Proyección SARIMA de la variación a/a con intervalos de 80 % y 95 %",
          "[Ignacio Montero] Cerca de cero hasta fin de año, por lo que 2026 cerraría con −0,5 %. En 2027 la actividad "
          "se recupera gradualmente, ayudada por la base de comparación baja. Los intervalos son amplios: es parte del "
          "mensaje, no un defecto.")
imagen(s, "09_proyeccion.png", Inches(0.5), Inches(1.6), ancho=Inches(8.6), alto=Inches(3.6))
filas = [["Mes", "SARIMA", "IC 80 %"]]
for fecha in ["2026-10-01", "2026-12-01", "2027-03-01", "2027-06-01", "2027-09-01"]:
    r = proy.loc[fecha]
    filas.append([mes_es(pd.Timestamp(fecha)), num(r["aa_sarima"]) + " %",
                  f"{num(r['aa_inf80'])} a {num(r['aa_sup80'])}"])
tabla_ppt(s, filas, Inches(9.3), Inches(1.8), [Inches(1.4), Inches(1.2), Inches(1.6)], tam=14)
tarjeta(s, Inches(0.8), Inches(5.35), Inches(3.6), Inches(1.55), "−0,5 %", "Crecimiento 2026 (promedio anual)", ROJO)
tarjeta(s, Inches(4.7), Inches(5.35), Inches(3.6), Inches(1.55), f"+{num(PROM)} %", "Promedio próximos 12 meses")
tarjeta(s, Inches(8.6), Inches(5.35), Inches(4.2), Inches(1.55), "−0,1 %", "Lo que diría el benchmark ingenuo", GRIS)

# ============================================================ 12. DASHBOARD
s = nueva("El monitor en una sola vista · dashboard en Python desde la base SQL", None,
          "[Ignacio Montero] Este es el monitor que reemplaza al Power BI. Arriba: la serie principal con el último dato, "
          "el promedio móvil calculado en SQL y la proyección con sus intervalos junto al benchmark. A la derecha, el "
          "semáforo: rojo en actividad, desempleo, IMCE, Brent e incertidumbre; amarillo en inflación y dólar; verde en "
          "cobre y TPM. Abajo: la serie desestacionalizada, la caída minera y el error de cada modelo. Se regenera con "
          "un comando, sin pasos manuales.")
imagen(s, RAIZ / "dashboard" / "dashboard_imacec.png", Inches(0.45), Inches(1.05), ancho=Inches(12.45), alto=Inches(5.95))

# ============================================================ 13. RIESGOS
s = nueva("Los riesgos están sesgados a la baja", "Qué podría desviar la actividad de nuestra proyección",
          "[Ignacio Montero] La proyección del SARIMA no incorpora estos factores, por eso los discutimos aparte. "
          "Pesan más los riesgos a la baja: el petróleo y la inflación limitan al Banco Central y el empleo se deteriora.")
for i, (titulo, color, items) in enumerate([
        ("▼  A la baja", ROJO, ["Petróleo sobre 120 USD: costos e inflación.",
                               "Inflación 4,7 %: sin recortes de TPM; incluso podría subir.",
                               "Desempleo cerca de 10 %: menos consumo.",
                               "Expectativas pesimistas e incertidumbre: menos inversión."]),
        ("▲  Al alza", VERDE, ["Rebote minero con el cobre en máximos (6,6 USD/lb).",
                              "Si el shock del petróleo es transitorio, espacio para bajar la TPM.",
                              "Base de comparación baja en 2026.",
                              "Mejora del IMCE (el mejor indicador adelantado antes de 2020)."])]):
    x = Inches(0.7 + i * 6.25)
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, Inches(1.7), Inches(5.9), Inches(4.9))
    c.fill.solid(); c.fill.fore_color.rgb = CLARO; c.line.color.rgb = color; c.adjustments[0] = 0.05
    texto(s, x + Inches(0.3), Inches(1.85), Inches(5.3), Inches(0.6), titulo, tam=24, color=color, negrita=True)
    vinetas(s, x + Inches(0.3), Inches(2.6), Inches(5.3), Inches(3.9), items, tam=21)

# ============================================================ 14. CONCLUSIONES
s = nueva("Qué le recomendamos al comité", "Conclusiones, limitaciones y próximos pasos",
          "[Ignacio Montero] Cerramos con la recomendación y con lo que el análisis no puede decir. Todo el trabajo se "
          "reproduce desde el repositorio: informe, presentación y dashboard salen del mismo código.")
vinetas(s, Inches(0.7), Inches(1.7), Inches(6.2), Inches(5.2), [
    f"Planificar con un crecimiento cercano a +{num(PROM)} % en los próximos 12 meses y −0,5 % para 2026.",
    "Seguir mes a mes la minería, la inflación y el desempleo: son los que moverían la proyección.",
    "Usar el SARIMA como modelo base: es el único que supera al ingenuo.",
    "Leer la proyección con sus intervalos, no como un número exacto."], tam=21)
c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(7.3), Inches(1.7), Inches(5.6), Inches(4.9))
c.fill.solid(); c.fill.fore_color.rgb = CLARO; c.line.color.rgb = GRIS; c.adjustments[0] = 0.05
texto(s, Inches(7.55), Inches(1.85), Inches(5.2), Inches(0.5), "Limitaciones", tam=20, color=GRANATE, negrita=True)
vinetas(s, Inches(7.55), Inches(2.45), Inches(5.2), Inches(4), [
    "Pocos datos (88 meses de entrenamiento) y pandemia en la muestra.",
    "Datos revisados, no los publicados en su momento.",
    "Las correlaciones no miden efectos causales de la TPM.",
    "Con más tiempo: SARIMAX con IMCE y TPM, variable de pandemia y proyección por componentes."], tam=18)

# ============================================================ 15. PREGUNTAS
s = prs.slides.add_slide(VACIO)
fondo = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
fondo.fill.solid(); fondo.fill.fore_color.rgb = GRANATE; fondo.line.fill.background()
texto(s, Inches(0.9), Inches(2.4), Inches(11.5), Inches(1.2), "¿Preguntas?", tam=48, color=RGBColor(0xFF, 0xFF, 0xFF), negrita=True)
texto(s, Inches(0.9), Inches(3.6), Inches(11.5), Inches(1.5),
      ["Repositorio: github.com/vicentefuentesm/proyecto-imacec (versión final: tag hito-3)",
       "Ejercicio académico: la proyección no es un pronóstico oficial."], tam=20, color=RGBColor(0xFF, 0xDD, 0xE4))
s.notes_slide.notes_text_frame.text = "Cualquier integrante puede responder sobre cualquier parte del trabajo, incluido el código."

SALIDA.parent.mkdir(exist_ok=True)
prs.save(SALIDA)
print(f"[OK] Presentación guardada en {SALIDA} ({len(prs.slides._sldIdLst)} láminas)")
