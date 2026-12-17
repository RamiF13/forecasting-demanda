WITH panel AS (
    SELECT
        "date",
        store_number,
        family,
        sales,
        SUM(CASE WHEN sales > 0 THEN 1 ELSE 0 END) OVER (
            PARTITION BY store_number, family
            ORDER BY "date"
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS dias_con_venta,
        AVG(sales) OVER (
            PARTITION BY store_number, family
            ORDER BY "date"
            ROWS BETWEEN 27 PRECEDING AND CURRENT ROW
        ) AS promedio_28,
        SUM(sales) OVER (
            PARTITION BY store_number, "date"
        ) AS venta_tienda_dia
    FROM {{ ref('int_train_full') }}
),
rachas AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY store_number, family, dias_con_venta
            ORDER BY "date"
        ) - 1 AS racha_ceros,
        FIRST_VALUE(promedio_28) OVER (
            PARTITION BY store_number, family, dias_con_venta
            ORDER BY "date"
        ) AS promedio_previo
    FROM panel
),
marcas AS (
    SELECT
        "date",
        store_number,
        family,
        dias_con_venta = 0 AS not_launched,
        (
            dias_con_venta > 0
            AND racha_ceros >= 5
            AND venta_tienda_dia > 0
            AND racha_ceros * promedio_previo >= 10
        ) AS outage
    FROM rachas
)
SELECT
    "date",
    store_number,
    family,
    not_launched,
    outage,
    not_launched OR outage AS false_zero
FROM marcas