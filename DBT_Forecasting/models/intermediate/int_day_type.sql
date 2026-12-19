
SELECT
    tf."date",
    tf.store_number,
    CASE MIN(
        CASE
            WHEN h.type = 'Holiday' AND NOT h.transferred THEN 1
            WHEN h.type = 'Transfer' THEN 1
            WHEN h.type = 'Bridge' THEN 2
            WHEN h.type = 'Additional' THEN 3
            WHEN h.type = 'Event' THEN 4
            WHEN h.type = 'Work Day' THEN 5
        END
    )
        WHEN 1 THEN 'Holiday'
        WHEN 2 THEN 'Bridge'
        WHEN 3 THEN 'Additional'
        WHEN 4 THEN 'Event'
        WHEN 5 THEN 'Work Day'
        ELSE 'Normal'
    END AS day_type
FROM (SELECT DISTINCT "date", store_number FROM {{ ref('int_train_full') }}) AS tf
LEFT JOIN {{ ref('stg_stores') }} AS s
    ON tf.store_number = s.store_number
LEFT JOIN {{ ref('stg_holidays_events') }} AS h
    ON h.date = tf."date"
    AND (
        h.locale = 'National'
        OR (h.locale = 'Regional' AND h.locale_name = s.state)
        OR (h.locale = 'Local' AND h.locale_name = s.city)
    )
    AND h.description NOT LIKE 'Terremoto%'
GROUP BY tf."date", tf.store_number