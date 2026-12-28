import time
from pathlib import Path

import joblib

from cargar_mart import cargar_mart
from features import preparar_features
from filtrar_entrenamiento import filtrar_entrenamiento
from modelo import entrenar_relativo

ARCHIVO_MODELO = Path(__file__).resolve().parents[1] / 'modelos' / 'modelo_final.joblib'
SEMILLA = 1

def entrenar_final():
    """Entrena el modelo con todos los datos del mart y lo guarda en modelos/modelo_final.joblib, junto con la última fecha que vio."""
    inicio = time.time()
    df = preparar_features(filtrar_entrenamiento(cargar_mart()))
    print(f"Datos cargados en {(time.time() - inicio) / 60:.1f} min")

    entrenado = entrenar_relativo(df, semilla=SEMILLA)
    entrenado['entrenado_hasta'] = df['date'].max()

    ARCHIVO_MODELO.parent.mkdir(exist_ok=True)
    joblib.dump(entrenado, ARCHIVO_MODELO)

    series = df.groupby(['store_number', 'family'], observed=True).ngroups
    print(f"Modelo entrenado con {series} series, del {df['date'].min().date()} al {entrenado['entrenado_hasta'].date()}")
    print(f"Guardado en {ARCHIVO_MODELO} ({ARCHIVO_MODELO.stat().st_size / 1e6:.1f} MB)")
    print(f"Listo en {(time.time() - inicio) / 60:.1f} min")


if __name__ == '__main__':
    entrenar_final()