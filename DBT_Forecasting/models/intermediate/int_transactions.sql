SELECT
    base."date",
    base.store_number,
    AVG(t.transactions) OVER (
        PARTITION BY base.store_number
        ORDER BY base."date"
        ROWS BETWEEN 16 PRECEDING AND 10 PRECEDING
    ) AS transactions_avg_7,
    AVG(t.transactions) OVER (
        PARTITION BY base.store_number
        ORDER BY base."date"
        ROWS BETWEEN 37 PRECEDING AND 10 PRECEDING
    ) AS transactions_avg_28
FROM (SELECT DISTINCT "date", store_number FROM {{ ref('int_train_full') }}) AS base
LEFT JOIN {{ ref('stg_transactions') }} AS t
    ON base."date" = t."date"
    AND base.store_number = t.store_number