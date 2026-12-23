
import lightgbm as lgb
import pandas as pd

from features import separar_X_y


def lightgbm_default(df_entr, df_val, con_lag7=False, objetivo='regression', extra=None, params=None):
    """Recibe el entrenamiento y la validación de un corte preparados, entrena LightGBM sin las filas marcadas como cero falso o venta residual y devuelve la predicción para toda la validación, con los negativos llevados a 0. Con con_lag7=True suma lag_7: la predicción solo es válida para los días 1 a 7 del horizonte. objetivo es la función de pérdida ('regression', 'poisson' o 'tweedie'). extra es una lista de columnas adicionales para probar features nuevas. params es un diccionario de parámetros adicionales de LightGBM."""
    df_entr_limpio = df_entr[~df_entr['false_zero'] & ~df_entr['residual_sale']]
    X_entr, y_entr = separar_X_y(df_entr_limpio, con_lag7, extra)
    X_val, _ = separar_X_y(df_val, con_lag7, extra)
    modelo = lgb.LGBMRegressor(objective=objetivo, random_state=13, verbose=-1, **(params or {}))
    modelo.fit(X_entr, y_entr)
    return pd.Series(modelo.predict(X_val), index=X_val.index).clip(lower=0)