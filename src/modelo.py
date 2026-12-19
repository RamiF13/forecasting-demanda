
import lightgbm as lgb
import pandas as pd

from features import separar_X_y


def lightgbm_default(df_entr, df_val, con_lag7=False, objetivo='regression', extra=None):
    """...(docstring igual, agregando al final:) extra es una lista de columnas adicionales para probar features nuevas."""
    df_entr_limpio = df_entr[~df_entr['false_zero']]
    X_entr, y_entr = separar_X_y(df_entr_limpio, con_lag7, extra)
    X_val, _ = separar_X_y(df_val, con_lag7, extra)
    modelo = lgb.LGBMRegressor(objective=objetivo, random_state=13, verbose=-1)
    modelo.fit(X_entr, y_entr)
    return pd.Series(modelo.predict(X_val), index=X_val.index).clip(lower=0)