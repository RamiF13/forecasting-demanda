SELECT
    fz."date",
    fz.store_number,
    fz.family,
    p.sales
FROM {{ ref('int_false_zeros') }} AS fz
INNER JOIN {{ ref('int_train_full') }} AS p
    ON fz."date" = p."date"
    AND fz.store_number = p.store_number
    AND fz.family = p.family
WHERE fz.false_zero
    AND p.sales <> 0