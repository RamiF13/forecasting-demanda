
import pandas as pd

def separar_corte(df, corte, horizonte=10):
    """Recibe el DataFrame y un corte, devuelve el entrenamiento completo y la validación sin las filas marcadas como cero falso."""
    fin_validacion = corte + pd.Timedelta(days=horizonte)
    entrenamiento = df[df['date'] < corte]
    validacion = df[(df['date'] >= corte) & (df['date'] < fin_validacion) & ~df['false_zero']]
    return entrenamiento, validacion