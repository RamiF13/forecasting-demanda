
WITH base AS (
    SELECT
        "date",
        store_number,
        family,
        onpromotion,
        AVG(onpromotion) OVER (
            PARTITION BY store_number, family
            ORDER BY "date"
            ROWS BETWEEN 28 PRECEDING AND 1 PRECEDING
        ) AS promo_media_28,
        SUM(onpromotion) OVER (
            PARTITION BY store_number, "date"
        ) AS store_promotions
    FROM {{ ref('int_train_full') }}
)
SELECT
    "date",
    store_number,
    family,
    onpromotion / NULLIF(promo_media_28, 0) AS promo_intensity,
    store_promotions
FROM base