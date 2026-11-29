-- ============================================================
-- Etapa 5 (Hito 3): Vistas para el análisis y el dashboard
-- Proyecto IMACEC
-- ============================================================
-- Estas vistas son la puerta de entrada de Python a la base:
-- los notebooks y el dashboard leen desde aquí, no desde
-- archivos editados a mano.
-- ============================================================

DROP VIEW IF EXISTS vista_mensual;

-- ------------------------------------------------------------
-- Vista 1: panel mensual de las 12 series
-- ------------------------------------------------------------
-- JOIN: agrega el nombre, la frecuencia y el tema de cada serie.
-- GROUP BY: lleva las series diarias (TPM y dólar) a frecuencia
-- mensual con el promedio del mes. En las series mensuales hay
-- un solo dato por mes, así que el promedio no cambia nada.
-- La fecha queda en el día 1 de cada mes, igual que el BCCh.
-- ------------------------------------------------------------
CREATE VIEW vista_mensual AS
SELECT
    s.id_serie,
    s.nombre,
    t.tema,
    s.frecuencia,
    date(o.fecha, 'start of month') AS mes,
    AVG(o.valor)                    AS valor,
    COUNT(o.valor)                  AS n_datos
FROM observaciones AS o
JOIN series AS s ON s.id_serie = o.id_serie
JOIN temas  AS t ON t.id_tema  = s.id_tema
GROUP BY s.id_serie, s.nombre, t.tema, s.frecuencia, date(o.fecha, 'start of month');

DROP VIEW IF EXISTS vista_imacec;

-- ------------------------------------------------------------
-- Vista 2: IMACEC con sus transformaciones de coyuntura
-- ------------------------------------------------------------
-- Funciones de ventana sobre cada componente del IMACEC:
--   LAG(valor, 1)  -> variación mensual (m/m, sin desestacionalizar)
--   LAG(valor, 12) -> variación interanual (a/a): nuestra variable objetivo
--   AVG(...) ROWS 2 PRECEDING -> promedio móvil de 3 meses de la a/a
-- PARTITION BY evita mezclar el IMACEC Total con el Minero o el No Minero.
-- ------------------------------------------------------------
CREATE VIEW vista_imacec AS
WITH base AS (
    SELECT nombre, mes, valor,
           LAG(valor, 1)  OVER (PARTITION BY id_serie ORDER BY mes) AS valor_mes_anterior,
           LAG(valor, 12) OVER (PARTITION BY id_serie ORDER BY mes) AS valor_hace_12_meses
    FROM vista_mensual
    WHERE nombre IN ('IMACEC Total', 'IMACEC Minero', 'IMACEC No Minero')
)
SELECT nombre, mes, valor,
       100.0 * (valor / valor_mes_anterior  - 1) AS var_mensual_pct,
       100.0 * (valor / valor_hace_12_meses - 1) AS var_interanual_pct,
       AVG(100.0 * (valor / valor_hace_12_meses - 1)) OVER (
           PARTITION BY nombre ORDER BY mes ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
       ) AS var_interanual_pm3
FROM base;
