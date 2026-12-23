WITH base AS (
    SELECT
        panel."date",
        panel.store_number,
        panel.family,
        CASE
            WHEN wd.work_day AND NOT fz.false_zero AND NOT rs.residual_sale THEN panel.sales
            ELSE NULL
        END AS sales_lag
    FROM {{ref('int_train_full')}} AS panel
    LEFT JOIN {{ref('int_work_day')}} AS wd
        ON panel.date = wd.date
        AND panel.store_number = wd.store_number
        AND panel.family = wd.family
    LEFT JOIN {{ref('int_false_zeros')}} AS fz
        ON panel.date = fz.date
        AND panel.store_number = fz.store_number
        AND panel.family = fz.family
    LEFT JOIN {{ref('int_residual_sales')}} AS rs
        ON panel.date = rs.date
        AND panel.store_number = rs.store_number
        AND panel.family = rs.family
)
SELECT 
    "date",
    store_number,
    family,
    AVG(sales_lag) OVER(
        PARTITION BY store_number, family
        ORDER BY "date"
        ROWS BETWEEN 16 PRECEDING AND 10 PRECEDING
    ) AS avg_7,
    AVG(sales_lag) OVER(
        PARTITION BY store_number, family
        ORDER BY "date"
        ROWS BETWEEN 37 PRECEDING AND 10 PRECEDING
    ) AS avg_28,
    LAG(sales_lag, 7) OVER(
        PARTITION BY store_number, family
        ORDER BY "date"
    ) AS lag_7,
    LAG(sales_lag, 14) OVER(
        PARTITION BY store_number, family
        ORDER BY "date"
    ) AS lag_14,
    LAG(sales_lag, 21) OVER(
        PARTITION BY store_number, family
        ORDER BY "date"
    ) AS lag_21,
    LAG(sales_lag, 28) OVER(
        PARTITION BY store_number, family
        ORDER BY "date"
    ) AS lag_28,
    LAG(sales_lag, 60) OVER(
        PARTITION BY store_number, family
        ORDER BY "date"
    ) AS lag_60,
    LAG(sales_lag, 364) OVER(
        PARTITION BY store_number, family
        ORDER BY "date"
    ) AS lag_364
FROM base