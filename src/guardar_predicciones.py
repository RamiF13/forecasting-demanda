import io
import time

import pandas as pd
from sqlalchemy import Date, text

from baselines import naive_estacional
from cargar_mart import cargar_mart
from db import crear_engine
from features import preparar_features
from filtrar_entrenamiento import filtrar_entrenamiento
from generar_cortes import generar_cortes
from metricas import wmape
from modelo import lightgbm_relativo
from modelo_final import SEMILLA
from separar_corte import separar_corte

HORIZONTE = 10
VENTANAS_TEST = 7
TABLA = 'modelo.predicciones_historicas'


def armar_cortes(df):
    """Devuelve una lista de (etapa, corte) con los 19 cortes de validación y las 7 ventanas del test."""
    originales, inicio_test = generar_cortes(df)
    intermedios = [(a + (b - a) / 2).normalize() for a, b in zip(originales[:-1], originales[1:])]
    ventanas = [inicio_test + pd.Timedelta(days=HORIZONTE * i) for i in range(VENTANAS_TEST)]
    validacion = [('validacion', corte) for corte in sorted([*originales, *intermedios])]
    return validacion + [('test', ventana) for ventana in ventanas]


def predecir_cortes(df):
    """Entrena antes de cada corte con los datos anteriores y devuelve la venta real, la predicción del modelo, la del naive estacional y el error de cada día."""
    inicio = time.time()
    partes = []
    for etapa, corte in armar_cortes(df):
        df_entr, df_val = separar_corte(df, corte)
        parte = df_val[['date', 'store_number', 'family', 'sales']].copy()
        parte.insert(0, 'corte', corte)
        parte.insert(0, 'etapa', etapa)
        parte['naive'] = naive_estacional(df_entr, df_val)
        parte['prediccion'] = lightgbm_relativo(df_entr, df_val, semilla=SEMILLA)
        parte['error'] = parte['prediccion'] - parte['sales']  # positivo: predijo de más
        partes.append(parte)
        print(f"{etapa} {corte.date()} listo, {(time.time() - inicio) / 60:.1f} min")
    return pd.concat(partes, ignore_index=True).astype({'store_number': int, 'family': str})


def guardar(df):
    """Reemplaza la tabla modelo.predicciones_historicas. Si algo falla, queda la versión anterior."""
    esquema, nombre = TABLA.split('.')
    buffer = io.StringIO()
    df.to_csv(buffer, index=False, header=False)
    buffer.seek(0)
    with crear_engine().begin() as conexion:
        conexion.execute(text(f'CREATE SCHEMA IF NOT EXISTS {esquema}'))
        df.head(0).to_sql(nombre, conexion, schema=esquema, if_exists='replace', index=False, dtype={'corte': Date, 'date': Date})
        conexion.connection.cursor().copy_expert(f'COPY {TABLA} FROM STDIN WITH CSV', buffer)
        conexion.execute(text(f'ALTER TABLE {TABLA} ADD PRIMARY KEY (date, store_number, family)'))
        filas = conexion.execute(text(f'SELECT COUNT(*) FROM {TABLA}')).scalar()
    print(f"{filas:,} filas guardadas en {TABLA}".replace(',', '.'))


def resumir(df):
    """Muestra el WMAPE del total de 10 días de cada etapa, para comparar con los notebooks."""
    totales = df.groupby(['etapa', 'corte', 'store_number', 'family'])[['sales', 'naive', 'prediccion']].sum()
    for etapa in ['validacion', 'test']:
        cortes = [t for _, t in totales.loc[etapa].groupby('corte')]
        modelo = sum(wmape(t['sales'], t['prediccion']) for t in cortes) / len(cortes)
        naive = sum(wmape(t['sales'], t['naive']) for t in cortes) / len(cortes)
        print(f"{etapa}, {len(cortes)} cortes: error del total de 10 días {modelo:.2%} (naive {naive:.2%})")


if __name__ == '__main__':
    df_prep = preparar_features(filtrar_entrenamiento(cargar_mart()))
    predicciones = predecir_cortes(df_prep)
    guardar(predicciones)
    resumir(predicciones)