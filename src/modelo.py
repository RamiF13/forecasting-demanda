
import lightgbm as lgb
import pandas as pd

from features import separar_X_y


def lightgbm_default(df_entr, df_val):
    """Recibe el entrenamiento y la validación de un corte preparados, entrena LightGBM con valores por defecto y devuelve la predicción para la validación, con los negativos llevados a 0."""
    X_entr, y_entr = separar_X_y(df_entr)
    X_val, _ = separar_X_y(df_val)
    modelo = lgb.LGBMRegressor(random_state=13, verbose=-1)
    modelo.fit(X_entr, y_entr)
    return pd.Series(modelo.predict(X_val), index=X_val.index).clip(lower=0)