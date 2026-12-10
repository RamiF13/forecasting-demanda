
COLUMNAS_CATEGORICAS = ['store_number', 'family', 'week_day']
COLUMNAS_NUMERICAS = [
    'onpromotion', 'work_day', 'lag_14', 'lag_21', 'lag_28',
    'avg_7', 'avg_28', 'month_number', 'day_of_month', 'oil_price_filled',
]


def preparar_features(df):
    """Recibe el DataFrame filtrado y devuelve una copia con las columnas categóricas convertidas al tipo category."""
    return df.astype({col: 'category' for col in COLUMNAS_CATEGORICAS})


def separar_X_y(df):
    """Recibe un DataFrame preparado y devuelve las features (X) y el target (y)."""
    return df[COLUMNAS_CATEGORICAS + COLUMNAS_NUMERICAS], df['sales']