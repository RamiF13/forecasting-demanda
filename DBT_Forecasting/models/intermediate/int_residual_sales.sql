
WITH promedios AS (
    SELECT
        "date",
        store_number,
        family,
        sales,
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
)
SELECT
    "date",
    store_number,
    family,
    (
        sales > 0
        AND nivel_maximo >= 50
        AND promedio_5 < 0.01 * nivel_maximo
    ) AS residual_sale
FROM niveles