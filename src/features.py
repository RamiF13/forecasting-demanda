
COLUMNAS_CATEGORICAS = ['store_number', 'family', 'week_day']
COLUMNAS_NUMERICAS = [
    'onpromotion', 'work_day', 'lag_14', 'lag_21', 'lag_28',
    'avg_7', 'avg_28', 'month_number', 'day_of_month', 'oil_price_filled',
]


def preparar_features(df):
    """Recibe el DataFrame filtrado y devuelve una copia con las columnas categóricas convertidas al tipo category."""
    return df.astype({col: 'category' for col in COLUMNAS_CATEGORICAS})


def separar_X_y(df, con_lag7=False):
    """Recibe un DataFrame preparado y devuelve las features (X) y el target (y). Con con_lag7=True suma lag_7, válido solo para los días 1 a 7 del horizonte."""
    columnas = COLUMNAS_CATEGORICAS + COLUMNAS_NUMERICAS
    if con_lag7:
        columnas = columnas + ['lag_7']
    return df[columnas], df['sales']