
import pandas as pd

def separar_corte(df, corte, horizonte=10):
    """Recibe el DataFrame y un corte, devuelve el entrenamiento completo y la validación sin las filas marcadas como cero falso o venta residual."""
    fin_validacion = corte + pd.Timedelta(days=horizonte)
    entrenamiento = df[df['date'] < corte]
    en_horizonte = (df['date'] >= corte) & (df['date'] < fin_validacion)
    validacion = df[en_horizonte & ~df['false_zero'] & ~df['residual_sale']]
    return entrenamiento, validacion