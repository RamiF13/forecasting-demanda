
{{ config(materialized='view') }}

-- Los días a pronosticar: los que siguen a la última venta registrada.
-- La venta queda en nulo porque todavía no se conoce. Las promociones sí, porque se planifican.
SELECT
    t."date",
    t.store_number,
    t.family,
    NULL::double precision AS sales,
    t.onpromotion
FROM {{ ref('stg_test') }} AS t
CROSS JOIN (SELECT MAX("date") AS ultima_venta FROM {{ ref('stg_train') }}) AS u
WHERE t."date" > u.ultima_venta
    AND t."date" <= u.ultima_venta + {{ var('horizonte') }}