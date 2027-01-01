WITH base AS (
    SELECT
        panel."date",
        panel.store_number,
        panel.family,
        CASE
            WHEN wd.work_day
                AND SUM(panel.sales) OVER (PARTITION BY panel.store_number, panel."date") > 0
                AND NOT fz.false_zero
                AND NOT rs.residual_sale
            THEN panel.sales
            ELSE NULL
        END AS sales_lag
    FROM (
        SELECT "date", store_number, family, sales FROM {{ref('int_train_full')}}
        UNION ALL
        SELECT "date", store_number, family, sales FROM {{ref('int_future')}}
    ) AS panel
    LEFT JOIN {{ref('int_work_day')}} AS wd
        ON panel."date" = wd."date"
        AND panel.store_number = wd.store_number
        AND panel.family = wd.family
    LEFT JOIN {{ref('int_false_zeros')}} AS fz
        ON panel."date" = fz."date"
        AND panel.store_number = fz.store_number
        AND panel.family = fz.family
    LEFT JOIN {{ref('int_residual_sales')}} AS rs
        ON panel."date" = rs."date"
        AND panel.store_number = rs.store_number
        AND panel.family = rs.family
),
sin_diciembre AS (
    SELECT
        "date",
        store_number,
        family,
        sales_lag AS semana_1,
        LAG(sales_lag, 1) OVER mismo_dia AS semana_2,
        LAG(sales_lag, 2) OVER mismo_dia AS semana_3,
        AVG(sales_lag) OVER (
            mismo_dia ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
        ) AS promedio_4
    FROM base
    WHERE EXTRACT(MONTH FROM "date") <> 12
    WINDOW mismo_dia AS (
        PARTITION BY store_number, family, EXTRACT(ISODOW FROM "date")
        ORDER BY "date"
    )
),
referencias AS (
    SELECT
        *,
        EXTRACT(ISODOW FROM "date") AS dia_semana,
        CASE
            WHEN EXTRACT(MONTH FROM "date") = 12
                THEN "date" - 7 * CEIL(EXTRACT(DAY FROM "date") / 7.0)::int
            ELSE "date"
        END AS fecha_referencia,
        COUNT(CASE WHEN EXTRACT(MONTH FROM "date") <> 12 THEN sales_lag END) OVER (
            PARTITION BY store_number, family, EXTRACT(ISODOW FROM "date")
            ORDER BY "date"
        ) AS dias_validos
    FROM base
),
ultimos_10 AS (
    SELECT
        store_number,
        family,
        dia_semana,
        dias_validos,
        AVG(sales_lag) OVER (
            PARTITION BY store_number, family, dia_semana
            ORDER BY "date"
            ROWS BETWEEN 9 PRECEDING AND CURRENT ROW
        ) AS promedio_10
    FROM referencias
    WHERE sales_lag IS NOT NULL
        AND EXTRACT(MONTH FROM "date") <> 12
),
completa AS (
    SELECT
        r."date",
        r.store_number,
        r.family,
        r.sales_lag,
        s.semana_1,
        s.semana_2,
        s.semana_3,
        s.promedio_4,
        u.promedio_10
    FROM referencias AS r
    LEFT JOIN sin_diciembre AS s
        ON r.fecha_referencia = s."date"
        AND r.store_number = s.store_number
        AND r.family = s.family
    LEFT JOIN ultimos_10 AS u
        ON r.dias_validos = u.dias_validos
        AND r.dia_semana = u.dia_semana
        AND r.store_number = u.store_number
        AND r.family = u.family
)
SELECT
    "date",
    store_number,
    family,
    AVG(sales_lag) OVER (serie ROWS BETWEEN 16 PRECEDING AND 10 PRECEDING) AS avg_7,
    AVG(sales_lag) OVER (serie ROWS BETWEEN 37 PRECEDING AND 10 PRECEDING) AS avg_28,
    LAG(sales_lag, 7) OVER serie AS lag_7,
    LAG(sales_lag, 14) OVER serie AS lag_14,
    LAG(sales_lag, 21) OVER serie AS lag_21,
    LAG(sales_lag, 28) OVER serie AS lag_28,
    LAG(sales_lag, 60) OVER serie AS lag_60,
    LAG(sales_lag, 364) OVER serie AS lag_364,
    LAG(semana_1, 14) OVER serie AS lag_14_normal,
    LAG(semana_2, 14) OVER serie AS lag_21_normal,
    LAG(semana_3, 14) OVER serie AS lag_28_normal,
    AVG(semana_1) OVER (serie ROWS BETWEEN 16 PRECEDING AND 10 PRECEDING) AS avg_7_normal,
    AVG(promedio_4) OVER (serie ROWS BETWEEN 16 PRECEDING AND 10 PRECEDING) AS avg_28_normal,
    LAG(promedio_10, 14) OVER serie AS nivel_mismo_dia
FROM completa
WINDOW serie AS (
    PARTITION BY store_number, family
    ORDER BY "date"
)