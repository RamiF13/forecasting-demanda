
COLUMNAS_CATEGORICAS = ['store_number', 'family', 'week_day']
COLUMNAS_NUMERICAS = [
    'onpromotion', 'work_day', 'lag_14_normal', 'lag_21_normal', 'lag_28_normal',
    'avg_7_normal', 'avg_28_normal', 'month_number', 'day_of_month', 'oil_price_filled',
]
CATEGORICAS_CANDIDATAS = ['store_type', 'cluster', 'day_type']

def preparar_features(df):
    """Recibe el DataFrame filtrado y devuelve una copia con las columnas categóricas (las del modelo y las candidatas) convertidas al tipo category."""
    return df.astype({col: 'category' for col in COLUMNAS_CATEGORICAS + CATEGORICAS_CANDIDATAS})


def separar_X_y(df, con_lag7=False, extra=None):
    """Recibe un DataFrame preparado y devuelve las features (X) y el target (y). Con con_lag7=True suma lag_7, válido solo para los días 1 a 7 del horizonte. extra es una lista de columnas adicionales para probar features nuevas."""
    columnas = COLUMNAS_CATEGORICAS + COLUMNAS_NUMERICAS
    if con_lag7:
        columnas = columnas + ['lag_7']
    if extra:
        columnas = columnas + list(extra)
    return df[columnas], df['sales']