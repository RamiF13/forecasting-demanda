
import pandas as pd

def filtrar_entrenamiento(df, umbral_ceros=0.9, dias_iniciales=37):
    """Recibe el DF del mart, excluye las series con más del 90% de ceros entre sus días reales (sin contar los ceros falsos) y los primeros 37 días del período, y devuelve el DataFrame filtrado."""
    claves = [df['store_number'], df['family']]
    ceros_reales = ((df['sales'] == 0) & ~df['false_zero']).groupby(claves).transform('sum')
    dias_reales = (~df['false_zero']).groupby(claves).transform('sum')
    prop_ceros = (ceros_reales / dias_reales).fillna(1)
    corte = df['date'].min() + pd.Timedelta(days=dias_iniciales)
    return df[(prop_ceros <= umbral_ceros) & (df['date'] >= corte)]