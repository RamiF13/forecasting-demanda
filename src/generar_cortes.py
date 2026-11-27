import pandas as pd


def generar_cortes(df, n_cortes=10, dias_historia=365, ventanas_test=7, horizonte=10):
    """Recibe el DataFrame filtrado y devuelve los cortes de validación y la fecha de inicio del test."""
    inicio_test = df['date'].max() - pd.Timedelta(days=ventanas_test * horizonte - 1)
    primer_corte = df['date'].min() + pd.Timedelta(days=dias_historia)
    ultimo_corte = inicio_test - pd.Timedelta(days=horizonte)
    cortes = pd.date_range(start=primer_corte, end=ultimo_corte, periods=n_cortes)
    return cortes, inicio_test