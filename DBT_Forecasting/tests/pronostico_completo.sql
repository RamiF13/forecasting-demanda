
-- El mart de pronóstico tiene que tener todas las series del panel en cada día del horizonte
WITH esperado AS (
    SELECT COUNT(*) AS series
    FROM (SELECT DISTINCT store_number, family FROM {{ ref('int_train_full') }}) AS s
),
real AS (
    SELECT COUNT(*) AS filas, COUNT(DISTINCT "date") AS dias
    FROM {{ ref('mart_forecast_dataset') }}
)
SELECT *
FROM esperado
CROSS JOIN real
WHERE real.dias <> {{ var('horizonte') }}
    OR real.filas <> esperado.series * {{ var('horizonte') }}