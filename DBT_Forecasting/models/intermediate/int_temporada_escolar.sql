
{% set dias_antes = 28 %}
{% set dias_despues = 7 %}

SELECT
    tf."date",
    tf.store_number,
    CASE
        WHEN tf."date" - ic.fecha_inicio BETWEEN -{{ dias_antes }} AND {{ dias_despues }}
            THEN tf."date" - ic.fecha_inicio
    END AS dias_inicio_clases
FROM (SELECT DISTINCT "date", store_number FROM {{ ref('int_train_full') }}) AS tf
LEFT JOIN {{ ref('stg_stores') }} AS s
    ON tf.store_number = s.store_number
LEFT JOIN {{ ref('regimen_escolar') }} AS r
    ON s.state = r.state
LEFT JOIN {{ ref('inicio_clases') }} AS ic
    ON ic.regimen_escolar = r.regimen_escolar
    AND ic.anio = EXTRACT(YEAR FROM tf."date")