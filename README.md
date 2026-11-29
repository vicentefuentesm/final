# Monitor de Coyuntura y Proyección Macroeconómica — IMACEC

Proyecto semestral de **Ciencia de Datos para Economía (ICO09425)**, Universidad Diego Portales.
Profesor: Luis Cuevas Parra.

**Integrantes:** Matías Pinto, Matías Araya, Vicente Fuentes Martínez e Ignacio Montero.

## 1. Descripción y pregunta de investigación

Actuamos como el área de estudios de una institución que sigue la actividad económica de Chile.
La variable objetivo es la **variación interanual del IMACEC** (Índice Mensual de Actividad Económica).

> **Pregunta:** ¿Cuál es nuestra proyección para la variación interanual del IMACEC durante los
> próximos 12 meses, en qué evidencia y modelos se sustenta, y cuáles son los principales riesgos
> del escenario?

**Respuesta corta (Hito 3):** la actividad está estancada (−0,1 % a/a en septiembre de 2026 y
−0,5 % en promedio en 2026), arrastrada por la caída de la producción minera. El SARIMA, único
modelo que le gana al benchmark ingenuo fuera de muestra, proyecta una recuperación lenta:
**+0,8 % a/a en promedio entre octubre de 2026 y septiembre de 2027**, con intervalos amplios.
Los riesgos a la baja (shock del petróleo, inflación sobre la meta, desempleo cerca de 10 %)
pesan más que los riesgos al alza (rebote minero con el cobre en máximos).

## 2. Flujo del proyecto

```
API Banco Central de Chile ──► src/extraccion.py ──► src/carga_db.py ──► data/coyuntura.db (SQLite)
                                                                              │
                     sql/02_consultas_imacec.sql  (JOIN, GROUP BY, LAG)       │
                     sql/04_vistas_analisis.sql   (vistas para Python) ◄──────┘
                                                                              │
     notebooks/01_coyuntura_y_relaciones.ipynb  ◄── src/datos.py ◄────────────┤
     notebooks/02_modelos_y_pronostico.ipynb    ──► tablas proyeccion_imacec  │
                                                    y pronosticos_oos ────────┤
     src/dashboard.py  ◄──────────────────────────────────────────────────────┘
          └──► dashboard/dashboard_imacec.png  (se usa en la presentación)
```

## 3. Datos

12 series mensuales y diarias de la API de la Base de Datos Estadísticos del **Banco Central de Chile**
(enero de 2010 en adelante, fecha de corte **31 de octubre de 2026**):

| Tema | Series |
|---|---|
| Actividad | IMACEC Total (objetivo), IMACEC Minero, IMACEC No Minero, comercio al por menor, IMCE |
| Precios | IPC (variación mensual; con ella se calcula la inflación de 12 meses) |
| Mercado laboral | Tasa de desocupación (ajustada estacionalmente) |
| Política monetaria | TPM (diaria, se lleva a promedio mensual en SQL) |
| Sector externo e internacional | Dólar observado (diario), cobre BML, petróleo Brent, EPU Chile |

El detalle de códigos y la razón económica de cada serie está en `docs/Hito2_Imacec.xlsx`.

## 4. Estructura del repositorio

```
proyecto-imacec/
├── README.md
├── requirements.txt
├── ejecutar_todo.py             # corre notebooks, dashboard, informe y presentación
├── .env.example                 # plantilla de credenciales (el .env real NO se sube)
├── .gitignore
├── data/                        # coyuntura.db se genera localmente (no se sube)
├── sql/
│   ├── 01_esquema.sql           # 3 tablas: temas, series, observaciones
│   ├── 02_consultas_imacec.sql  # JOIN, GROUP BY y función de ventana (Hito 2)
│   ├── 03_revision_base.sql     # control de cobertura de cada serie
│   └── 04_vistas_analisis.sql   # vistas vista_mensual y vista_imacec (Hito 3)
├── src/
│   ├── config.py                # rutas, credenciales (.env) y catálogo de 12 series
│   ├── extraccion.py            # descarga desde la API del BCCh
│   ├── carga_db.py              # carga a SQLite (idempotente)
│   ├── verificar_base.py        # revisión de la base
│   ├── consultas.py             # ejecuta las consultas del Hito 2
│   ├── datos.py                 # lee las vistas SQL para el análisis (Hito 3)
│   ├── dashboard.py             # genera el dashboard en Python (Hito 3)
│   └── exportar_powerbi.py      # vista del Hito 2 (el monitor ahora es en Python)
├── notebooks/
│   ├── construir_notebooks.py           # fuente de los notebooks
│   ├── 01_coyuntura_y_relaciones.ipynb  # diagnóstico, STL, correlaciones, ADF
│   └── 02_modelos_y_pronostico.ipynb    # modelos, evaluación OOS, proyección y riesgos
├── reports/
│   ├── figuras/                 # figuras que usan el informe y la presentación
│   ├── resultados/              # métricas, pronósticos y proyección en CSV
│   ├── generar_informe.py       # arma el informe PDF desde figuras y resultados
│   └── generar_presentacion.py  # arma la presentación PPTX desde figuras y resultados
├── dashboard/
│   ├── dashboard_imacec.png
│   └── README_dashboard.md
└── docs/
    ├── Hito2_Imacec.xlsx
    ├── Informe_Final_Hito3_IMACEC.pdf
    └── Presentacion_Hito3_IMACEC.pptx
```

## 5. Cómo reproducir el proyecto de principio a fin

```bash
git clone https://github.com/vicentefuentesm/proyecto-imacec.git
cd proyecto-imacec
pip install -r requirements.txt

# Credenciales del Banco Central (registro gratuito en si3.bcentral.cl)
cp .env.example .env          # en PowerShell: Copy-Item .env.example .env
# completar BCCH_USUARIO, BCCH_PASSWORD y BCCH_TOKEN dentro de .env

# 1. Descargar las 12 series y cargarlas en la base SQL (fecha de corte fija = reproducible)
python src/carga_db.py --hasta 2026-10-31
#    Debe terminar con 12 [OK], ningún [ERROR] y 10.397 observaciones.

# 2. (opcional) Revisar la base y las consultas SQL del Hito 2
python src/verificar_base.py
python src/consultas.py

# 3. Análisis y modelos (los notebooks leen la base a través de las vistas SQL)
jupyter nbconvert --to notebook --execute --inplace notebooks/01_coyuntura_y_relaciones.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_modelos_y_pronostico.ipynb

# 4. Dashboard (lee la base, incluida la proyección que guardó el notebook 2)
python src/dashboard.py

# 5. Informe y presentación (leen las figuras y los CSV generados en los pasos 3 y 4)
python reports/generar_informe.py
python reports/generar_presentacion.py
```

**Atajo:** los pasos 3, 4 y 5 se ejecutan juntos con `python ejecutar_todo.py` (usa la base ya cargada).

El notebook 2 tarda alrededor de un minuto (reestima seis modelos en cada año de evaluación).
Los resultados que citan el informe y la presentación quedan en `reports/resultados/`.

## 6. Decisiones metodológicas principales

- **Variable objetivo:** variación a/a del IMACEC, estacionaria según ADF (el log del nivel no lo es).
- **Predictores siempre rezagados un mes:** cuando se publica el IMACEC de t−1, el resto de los datos de t−1 ya se conoce.
- **Partición cronológica:** entrenamiento 2011-09 a 2018-12 (88 meses) y evaluación 2019-01 a 2026-09 (93 meses).
- **Rezagos:** el BIC elige 1 rezago por serie (10 predictores); el AIC elegiría 60 predictores para 88 meses.
- **SARIMA(2,1,0)×(0,1,1)₁₂** sobre el log del IMACEC, elegido por AIC con el entrenamiento; residuos sin autocorrelación (Ljung-Box).
- **Hiperparámetros sin mirar el futuro:** `Pipeline`, `TimeSeriesSplit(5)` y `GridSearchCV` solo con el entrenamiento; ventana expansiva y reestimación anual.
- **Benchmark ingenuo:** caminata aleatoria (el último a/a observado).

## 7. Resultados de la evaluación fuera de muestra (un mes adelante, 93 meses)

| Modelo | RMSE (pp) | MAE (pp) | R² OOS vs. ingenuo |
|---|---|---|---|
| Ingenuo (benchmark) | 3,03 | 2,18 | 0,0 % |
| **SARIMA** | **2,95** | 2,20 | **+5,4 %** |
| AR(p) | 3,23 | 2,36 | −13,3 % |
| Lasso | 3,58 | 2,63 | −38,8 % |
| Random Forest | 5,44 | 3,56 | −220,7 % |
| Media histórica | 6,46 | 4,29 | −353,2 % |

## 8. Notas

- No subir `.env` ni `data/coyuntura.db` (ya están en `.gitignore`).
- No usar el modo `--demo` para la entrega.
- Ejercicio académico: la proyección no es un pronóstico oficial ni una recomendación.
- Versión final: tag `hito-3` en GitHub. El Hito 3 se trabaja en la rama `desarrollo-hito3`, que se integra a `main` con un pull request.
