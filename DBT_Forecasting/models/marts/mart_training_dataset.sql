
SELECT
    panel."date",
    panel.store_number,
    panel.family,
    panel.sales,
    panel.onpromotion,
    wd.work_day,
    fz.false_zero,
    rs.residual_sale,
    lags.lag_7,
    lags.lag_14,
    lags.lag_21,
    lags.lag_28,
    lags.avg_7,
    lags.avg_28,
    lags.lag_60,
    lags.lag_364,
    calendar.month_number,
    calendar.day_of_month,
    calendar.week_day,
    oil.oil_price_filled,
    stores."type" AS store_type,
    stores.cluster,
    dt.day_type,
    pr.promo_intensity,
    pr.store_promotions,
    te.dias_inicio_clases,
    calendar.dias_desde_cobro,
    tr.transactions_avg_7,
    tr.transactions_avg_28,
    lags.nivel_mismo_dia,
    CASE WHEN calendar.month_number = 12 THEN lags.lag_14 ELSE lags.lag_14_normal END AS lag_14_normal,
    CASE WHEN calendar.month_number = 12 THEN lags.lag_21 ELSE lags.lag_21_normal END AS lag_21_normal,
    CASE WHEN calendar.month_number = 12 THEN lags.lag_28 ELSE lags.lag_28_normal END AS lag_28_normal,
    CASE WHEN calendar.month_number = 12 THEN lags.avg_7 ELSE lags.avg_7_normal END AS avg_7_normal,
    CASE WHEN calendar.month_number = 12 THEN lags.avg_28 ELSE lags.avg_28_normal END AS avg_28_normal
        FROM {{ref('int_train_full')}} AS panel
    LEFT JOIN {{ref('int_work_day')}} AS wd
        ON panel."date" = wd."date"
        AND panel.store_number = wd.store_number
        AND panel.family = wd.family
    LEFT JOIN {{ref('int_lags')}} AS lags
        ON panel."date" = lags."date"
        AND panel.store_number = lags.store_number
        AND panel.family = lags.family
    LEFT JOIN {{ref('int_calendar')}} AS calendar
        ON panel."date" = calendar."date"
    LEFT JOIN {{ref('int_oil')}} as oil
        ON panel."date" = oil."date"
    LEFT JOIN {{ref('int_false_zeros')}} AS fz
        ON panel."date" = fz."date"
        AND panel.store_number = fz.store_number
        AND panel.family = fz.family
    LEFT JOIN {{ref('stg_stores')}} AS stores
        ON panel.store_number = stores.store_number
    LEFT JOIN {{ref('int_day_type')}} AS dt
        ON panel."date" = dt."date"
        AND panel.store_number = dt.store_number
    LEFT JOIN {{ref('int_promos')}} AS pr
        ON panel."date" = pr."date"
        AND panel.store_number = pr.store_number
        AND panel.family = pr.family
    LEFT JOIN {{ref('int_temporada_escolar')}} AS te
        ON panel."date" = te."date"
        AND panel.store_number = te.store_number
    LEFT JOIN {{ref('int_transactions')}} AS tr
        ON panel."date" = tr."date"
        AND panel.store_number = tr.store_number
    LEFT JOIN {{ref('int_residual_sales')}} AS rs
        ON panel."date" = rs."date"
        AND panel.store_number = rs.store_number
        AND panel.family = rs.family
