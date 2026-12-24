
SELECT
    "date",
    store_number,
    family,
    NOT (
        (EXTRACT(MONTH FROM "date") = 1 AND EXTRACT(DAY FROM "date") = 1)
        OR (EXTRACT(MONTH FROM "date") = 12 AND EXTRACT(DAY FROM "date") = 25)
    ) AS work_day
FROM {{ref('int_train_full')}}