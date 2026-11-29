# Dashboard del monitor de coyuntura (Python)

Según la guía del Hito 3, el monitor ya no se construye en Power BI: se genera en Python
y se incorpora en la presentación.

## Cómo regenerarlo

```bash
python src/dashboard.py
```

El script lee **solo la base SQL** (`data/coyuntura.db`):

- `vista_mensual` y `vista_imacec` (creadas por `sql/04_vistas_analisis.sql`);
- `proyeccion_imacec` y `pronosticos_oos`, que escribe `notebooks/02_modelos_y_pronostico.ipynb`.

Por eso, antes de regenerarlo hay que ejecutar el notebook 2. No hay pasos manuales.

## Qué muestra

1. **IMACEC a/a** desde 2022 con el **último dato destacado**, su **promedio móvil de 3 meses**
   (calculado en SQL con una función de ventana) y la **proyección SARIMA a 12 meses** con
   intervalos de 80 % y 95 %, junto al **benchmark ingenuo**.
2. **Semáforo de coyuntura:** último dato y cambio en 12 meses de 9 indicadores, coloreados según
   lo que significan para la actividad (reglas comentadas en `color_semaforo`).
3. **IMACEC desestacionalizado** con STL (indicador derivado).
4. **Componentes minero y no minero** (variación a/a calculada en SQL).
5. **Error de pronóstico fuera de muestra** (RMSE) de cada modelo en los mismos 93 meses.
