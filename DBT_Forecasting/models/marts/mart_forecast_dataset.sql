
SELECT
    futuro."date",
    futuro.store_number,
    futuro.family,
    futuro.onpromotion,
    NOT (
        (EXTRACT(MONTH FROM futuro."date") = 1 AND EXTRACT(DAY FROM futuro."date") = 1)
        OR (EXTRACT(MONTH FROM futuro."date") = 12 AND EXTRACT(DAY FROM futuro."date") = 25)
    ) AS work_day,
    EXTRACT(MONTH FROM futuro."date") AS month_number,
    EXTRACT(DAY FROM futuro."date") AS day_of_month,
    TRIM(TO_CHAR(futuro."date", 'Day')) AS week_day,
    petroleo.oil_price_filled,
    lags.nivel_mismo_dia,
    CASE WHEN EXTRACT(MONTH FROM futuro."date") = 12 THEN lags.lag_14 ELSE lags.lag_14_normal END AS lag_14_normal,
    CASE WHEN EXTRACT(MONTH FROM futuro."date") = 12 THEN lags.lag_21 ELSE lags.lag_21_normal END AS lag_21_normal,
    CASE WHEN EXTRACT(MONTH FROM futuro."date") = 12 THEN lags.lag_28 ELSE lags.lag_28_normal END AS lag_28_normal,
    CASE WHEN EXTRACT(MONTH FROM futuro."date") = 12 THEN lags.avg_7 ELSE lags.avg_7_normal END AS avg_7_normal,
    CASE WHEN EXTRACT(MONTH FROM futuro."date") = 12 THEN lags.avg_28 ELSE lags.avg_28_normal END AS avg_28_normal
FROM {{ ref('int_future') }} AS futuro
LEFT JOIN {{ ref('int_lags') }} AS lags
    ON futuro."date" = lags."date"
    AND futuro.store_number = lags.store_number
    AND futuro.family = lags.family
-- Último precio conocido del petróleo, repetido en todos los días
CROSS JOIN (
    SELECT oil_price_filled
    FROM {{ ref('int_oil') }}
    ORDER BY "date" DESC
    LIMIT 1
) AS petroleo