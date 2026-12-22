SELECT
    DISTINCT "date",
    EXTRACT(MONTH FROM "date") AS month_number,
    EXTRACT(DAY FROM "date") AS day_of_month,
    TRIM(TO_CHAR("date", 'Day')) AS week_day,
    CASE
        WHEN EXTRACT(DAY FROM "date") = 15
            OR "date" = (DATE_TRUNC('month', "date") + INTERVAL '1 month - 1 day')::date
            THEN 0
        WHEN EXTRACT(DAY FROM "date") < 15
            THEN EXTRACT(DAY FROM "date")
        ELSE EXTRACT(DAY FROM "date") - 15
    END AS dias_desde_cobro
FROM {{ref('int_train_full')}}