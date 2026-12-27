import lightgbm as lgb
import pandas as pd

from features import separar_X_y

PARAMS_ESTABLE = {
    'tweedie_variance_power': 1.1,
    'learning_rate': 0.03,
    'n_estimators': 600,
    'num_leaves': 63,
    'min_child_samples': 500,
    'subsample': 1.0,
    'subsample_freq': 1,
    'colsample_bytree': 0.6,
    'reg_lambda': 1,
}
LAGS_RELATIVOS = ['lag_14_normal', 'lag_21_normal', 'lag_28_normal', 'avg_7_normal', 'lag_60', 'lag_364']

def lightgbm_default(df_entr, df_val, con_lag7=False, objetivo='regression', extra=None, params=None):
    """Recibe el entrenamiento y la validación de un corte preparados, entrena LightGBM sin las filas marcadas como cero falso o venta residual y devuelve la predicción para toda la validación, con los negativos llevados a 0. Con con_lag7=True suma lag_7: la predicción solo es válida para los días 1 a 7 del horizonte. objetivo es la función de pérdida ('regression', 'poisson' o 'tweedie'). extra es una lista de columnas adicionales para probar features nuevas. params es un diccionario de parámetros adicionales de LightGBM."""
    df_entr_limpio = df_entr[~df_entr['false_zero'] & ~df_entr['residual_sale']]
    X_entr, y_entr = separar_X_y(df_entr_limpio, con_lag7, extra)
    X_val, _ = separar_X_y(df_val, con_lag7, extra)
    modelo = lgb.LGBMRegressor(objective=objetivo, random_state=13, verbose=-1, **(params or {}))
    modelo.fit(X_entr, y_entr)
    return pd.Series(modelo.predict(X_val), index=X_val.index).clip(lower=0)

def calcular_nivel(df, promedio_familia, columna='avg_28_normal'):
    """Devuelve el nivel de cada fila: el valor de columna o, si no tiene, su promedio de 28 días o el promedio de la familia, con un mínimo de 1."""
    de_familia = df['family'].astype(str).map(promedio_familia)
    nivel = df[columna].astype(float).fillna(df['avg_28_normal'].astype(float))
    return nivel.fillna(de_familia).clip(lower=1)


def armar_relativo(df, promedio_familia, nivel, extra=None):
    """Devuelve las features con los lags divididos por el nivel de la serie, y ese nivel."""
    nivel_serie = calcular_nivel(df, promedio_familia, nivel)
    X, _ = separar_X_y(df, extra=extra)
    lags = [c for c in LAGS_RELATIVOS if c in X.columns]
    return X.assign(**{c: X[c] / nivel_serie for c in lags}), nivel_serie


def entrenar_relativo(df_entr, extra=None, params=None, semilla=13, nivel='nivel_mismo_dia'):
    """Entrena LightGBM (tweedie) sobre la venta dividida por el nivel de la serie, con los lags divididos por ese mismo nivel y sin las filas marcadas como cero falso o venta residual. Cada fila pesa según su nivel, para que el error cuente igual que en unidades. extra es una lista de columnas adicionales. params reemplaza valores de PARAMS_ESTABLE. semilla controla el muestreo de filas y columnas. nivel es la columna que se usa como nivel de la serie. Devuelve un diccionario con el modelo y lo que hace falta para predecir."""
    params = {**PARAMS_ESTABLE, **(params or {})}
    semillas = {'bagging_seed': semilla, 'feature_fraction_seed': semilla, 'data_random_seed': semilla}

    limpio = df_entr[~df_entr['false_zero'] & ~df_entr['residual_sale']]
    promedio_familia = limpio.groupby(limpio['family'].astype(str))['sales'].mean()
    X_entr, nivel_entr = armar_relativo(limpio, promedio_familia, nivel, extra)

    pesos = nivel_entr ** (2 - params['tweedie_variance_power'])
    modelo = lgb.LGBMRegressor(objective='tweedie', random_state=13, verbose=-1, **params, **semillas)
    modelo.fit(X_entr, limpio['sales'] / nivel_entr, sample_weight=pesos)
    return {'modelo': modelo, 'promedio_familia': promedio_familia, 'nivel': nivel, 'extra': extra}


def predecir_relativo(entrenado, df):
    """Recibe lo que devuelve entrenar_relativo y un DataFrame preparado, y devuelve la predicción en unidades."""
    X, nivel_serie = armar_relativo(df, entrenado['promedio_familia'], entrenado['nivel'], entrenado['extra'])
    return pd.Series(entrenado['modelo'].predict(X), index=X.index) * nivel_serie


def lightgbm_relativo(df_entr, df_val, extra=None, params=None, semilla=13, nivel='nivel_mismo_dia'):
    """Entrena con entrenar_relativo y devuelve la predicción de la validación en unidades. Los parámetros son los de entrenar_relativo."""
    return predecir_relativo(entrenar_relativo(df_entr, extra, params, semilla, nivel), df_val)