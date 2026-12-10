
import pandas as pd

def naive_simple(df_entr, df_val):
    """Recibe el entrenamiento y la validación de un corte, y devuelve la predicción naive simple."""
    ultima_fecha = df_entr['date'].max()
    ultimo_dia = df_entr.loc[df_entr['date'] == ultima_fecha, ['store_number', 'family', 'sales']]
    pred = df_val[['store_number', 'family']].merge(ultimo_dia, on=['store_number', 'family'], how='left')['sales']
    pred.index = df_val.index
    return pred

def naive_estacional(df_entr, df_val):
    """Recibe el entrenamiento y la validación de un corte, y devuelve la predicción naive estacional."""
    ultima_fecha = df_entr['date'].max()
    ultima_semana = df_entr.loc[df_entr['date'] > ultima_fecha - pd.Timedelta(days=7), ['store_number', 'family', 'date', 'sales']]
    ultima_semana = ultima_semana.assign(dia_semana=ultima_semana['date'].dt.dayofweek).drop(columns='date')
    claves_val = df_val[['store_number', 'family']].assign(dia_semana=df_val['date'].dt.dayofweek)
    pred = claves_val.merge(ultima_semana, on=['store_number', 'family', 'dia_semana'], how='left')['sales']
    pred.index = df_val.index
    return pred