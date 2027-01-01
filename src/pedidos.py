import joblib
import numpy as np
import pandas as pd
from sqlalchemy import Date, text

from db import crear_engine
from features import COLUMNAS_CATEGORICAS
from modelo import predecir_relativo
from modelo_final import ARCHIVO_MODELO

TABLA = 'modelo.pedidos'
SERIE = ['store_number', 'family']
HORIZONTE = 10
UMBRAL_CEROS = 0.9  # el mismo de filtrar_entrenamiento
DIAS_PROMEDIO = 90

# Diciembre: (familia, primer día, último día, ajuste)
AJUSTES_DICIEMBRE = [
    ('FROZEN FOODS', 11, 20, 1.45),
    ('GROCERY II', 21, 31, 1.25),
    ('PLAYERS AND ELECTRONICS', 21, 31, 1.27),
]
# Útiles escolares: primer día con aviso, contado desde el inicio de clases
AVISO_DESDE = {'Costa': -35, 'Sierra': -25}


def predecir(entrenado):
    """Predice la venta de cada día de marts.mart_forecast_dataset, sin y con el ajuste de diciembre."""
    dias = pd.read_sql('SELECT * FROM marts.mart_forecast_dataset', crear_engine(), parse_dates=['date'])
    # separar_X_y pide la columna sales, que en las fechas futuras todavía no existe
    preparado = dias.assign(sales=np.nan).astype({col: 'category' for col in COLUMNAS_CATEGORICAS})
    dias['prediccion'] = predecir_relativo(entrenado, preparado)
    dias['prediccion_ajustada'] = dias['prediccion']
    for familia, desde, hasta, ajuste in AJUSTES_DICIEMBRE:
        tramo = (dias['family'] == familia) & (dias['date'].dt.month == 12) & dias['date'].dt.day.between(desde, hasta)
        dias.loc[tramo, 'prediccion_ajustada'] *= ajuste
    return dias


def cargar_series():
    """Devuelve de cada serie su margen, la proporción de días en cero, la venta total y el promedio por día de los últimos 3 meses."""
    return pd.read_sql(f"""
        SELECT store_number, family, g.margen_propio, g.porcentaje,
               COALESCE(AVG((m.sales = 0)::int) FILTER (WHERE NOT m.false_zero), 1) AS prop_ceros,
               SUM(m.sales) AS venta_total,
               COALESCE(AVG(m.sales) FILTER (WHERE NOT m.false_zero AND m.date > u.hasta - {DIAS_PROMEDIO}), 0) AS promedio
        FROM marts.mart_training_dataset AS m
        CROSS JOIN (SELECT MAX(date) AS hasta FROM marts.mart_training_dataset) AS u
        LEFT JOIN modelo.margenes AS g USING (store_number, family)
        GROUP BY store_number, family, g.margen_propio, g.porcentaje
    """, crear_engine())


def avisos_escolares(dias):
    """Devuelve el aviso de útiles escolares de cada tienda que está en temporada, según los días desde el inicio de clases de su región."""
    inicios = pd.read_sql("""
        SELECT s.store_number, regimen_escolar, i.fecha_inicio
        FROM staging.stg_stores AS s
        JOIN staging.regimen_escolar AS r USING (state)
        JOIN staging.inicio_clases AS i USING (regimen_escolar)
    """, crear_engine(), parse_dates=['fecha_inicio'])
    fechas = dias[['store_number', 'date']].drop_duplicates().merge(inicios, on='store_number').sort_values('date')
    desde_inicio = (fechas['date'] - fechas['fecha_inicio']).dt.days
    fechas.loc[desde_inicio.between(fechas['regimen_escolar'].map(AVISO_DESDE), 4), 'aviso'] = 'Temporada escolar: puede quedar corto'
    fechas.loc[desde_inicio.between(5, 14), 'aviso'] = 'Temporada escolar: puede sobrar'
    return fechas.dropna(subset='aviso').groupby('store_number')['aviso'].unique().str.join('. ')


def armar_pedidos(dias, series, escolares):
    """Devuelve la cantidad necesaria de cada tienda y familia para los 10 días. El pedido es esa cantidad menos el stock que informe el gerente."""
    pedidos = dias.groupby(SERIE)[['prediccion', 'prediccion_ajustada']].sum().reset_index().merge(series, on=SERIE, how='left')
    # El porcentaje va sobre la predicción ajustada, para que el margen crezca con el pedido en diciembre
    pedidos['margen'] = pedidos['margen_propio'].fillna(pedidos['prediccion_ajustada'] * pedidos['porcentaje'])
    pedidos['metodo'] = 'modelo'
    utiles = pedidos['family'] == 'SCHOOL AND OFFICE SUPPLIES'
    pedidos['aviso'] = None
    pedidos.loc[utiles, 'aviso'] = pedidos['store_number'].map(escolares)

    # El modelo también predice las series con las que no se entrenó: se reemplazan por el promedio, sin margen
    sin_modelo = pedidos['prop_ceros'] > UMBRAL_CEROS
    for columna in ['prediccion', 'prediccion_ajustada']:
        pedidos.loc[sin_modelo, columna] = pedidos['promedio'] * HORIZONTE
    pedidos.loc[sin_modelo, 'margen'] = 0
    pedidos.loc[sin_modelo, 'metodo'] = 'promedio'
    pedidos.loc[sin_modelo & (pedidos['promedio'] == 0), 'aviso'] = 'Sin ventas en los últimos 3 meses: decide el gerente'
    pedidos.loc[sin_modelo & (pedidos['venta_total'] == 0), 'aviso'] = 'La tienda no trabaja esta familia'

    necesaria = (pedidos['prediccion_ajustada'] + pedidos['margen']).clip(lower=0)
    pedidos['cantidad_necesaria'] = np.ceil(necesaria.round(6)).astype(int)
    pedidos = pedidos.assign(desde=dias['date'].min(), hasta=dias['date'].max())
    return pedidos[['desde', 'hasta', *SERIE, 'metodo', 'prediccion', 'prediccion_ajustada', 'margen', 'cantidad_necesaria', 'aviso']]


def guardar(pedidos):
    """Reemplaza la tabla modelo.pedidos. Si algo falla, queda la versión anterior."""
    esquema, nombre = TABLA.split('.')
    with crear_engine().begin() as conexion:
        pedidos.to_sql(nombre, conexion, schema=esquema, if_exists='replace', index=False, dtype={'desde': Date, 'hasta': Date})
        conexion.execute(text(f'ALTER TABLE {TABLA} ADD PRIMARY KEY (store_number, family)'))
    print(f"{len(pedidos)} filas guardadas en {TABLA}, del {pedidos['desde'].min():%d/%m/%Y} al {pedidos['hasta'].max():%d/%m/%Y}")


if __name__ == '__main__':
    dias = predecir(joblib.load(ARCHIVO_MODELO))
    pedidos = armar_pedidos(dias, cargar_series(), avisos_escolares(dias))
    guardar(pedidos)
    print(pedidos.groupby('metodo')['cantidad_necesaria'].agg(series='size', unidades='sum').to_string())
    print(pedidos['aviso'].value_counts().to_string())