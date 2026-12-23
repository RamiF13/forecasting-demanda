
WITH promedios AS (
    SELECT
        "date",
        store_number,
        family,
        sales,
        SUM(sales) OVER (PARTITION BY store_number, "date") AS venta_tienda_dia,
        AVG(sales) OVER (
            PARTITION BY store_number, family
            ORDER BY "date"
            ROWS BETWEEN 4 PRECEDING AND CURRENT ROW
        ) AS promedio_5,
        AVG(sales) OVER (
            PARTITION BY store_number, family
            ORDER BY "date"
            ROWS BETWEEN 27 PRECEDING AND CURRENT ROW
        ) AS promedio_28
    FROM {{ ref('int_train_full') }}
),
niveles AS (
    SELECT
        *,
        MAX(promedio_28) OVER (
            PARTITION BY store_number, family
            ORDER BY "date"
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS nivel_maximo
    FROM promedios
),
estados AS (
    SELECT
        *,
        nivel_maximo >= 50 AND promedio_5 < 0.01 * nivel_maximo AS apagada
    FROM niveles
)
SELECT
    "date",
    store_number,
    family,
    venta_tienda_dia > 0
    AND (
        apagada
        OR (
            nivel_maximo >= 50
            AND sales < 0.01 * nivel_maximo
            AND BOOL_OR(apagada) OVER (
                PARTITION BY store_number, family
                ORDER BY "date"
                ROWS BETWEEN CURRENT ROW AND 4 FOLLOWING
            )
        )
    ) AS residual_sale
FROM estados