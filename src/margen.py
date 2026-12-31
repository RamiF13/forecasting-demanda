import pandas as pd
from sqlalchemy import text

from db import crear_engine

TABLA = 'modelo.margenes'
SERIE = ['family', 'store_number']
DESDE = '2015-10-01'
VENTANAS_ESPECIALES = ['2015-12-09', '2016-04-21']  # compras de Navidad y terremoto
DIAS_VENTANA = 10
MINIMO_VENTANAS = 5

NIVELES = {'frescos': 0.60, 'compra ocasional': 0.80, 'vencen y licores': 0.90, 'resto': 0.95}
FAMILIAS = {
    'frescos': ['PRODUCE', 'SEAFOOD', 'BREAD/BAKERY', 'PREPARED FOODS', 'MEATS', 'POULTRY'],
    'vencen y licores': ['DAIRY', 'EGGS', 'DELI', 'LIQUOR,WINE,BEER'],
    'compra ocasional': [
        'AUTOMOTIVE', 'BOOKS', 'CELEBRATION', 'HARDWARE', 'HOME AND KITCHEN I', 'HOME AND KITCHEN II', 'HOME APPLIANCES',
        'LADIESWEAR', 'LAWN AND GARDEN', 'LINGERIE', 'MAGAZINES', 'PLAYERS AND ELECTRONICS', 'SCHOOL AND OFFICE SUPPLIES',
    ],
}
GRUPO_DE_FAMILIA = {familia: grupo for grupo, familias in FAMILIAS.items() for familia in familias}


def asignar_grupo(familias):
    """Recibe una columna de familias y devuelve el grupo de cada una. Las que no están en FAMILIAS son 'resto'."""
    return familias.map(GRUPO_DE_FAMILIA).fillna('resto')


def cargar_errores():
    """Devuelve el total de 10 días de cada serie en las ventanas de validación habituales, con lo que faltó (positivo) o sobró (negativo)."""
    consulta = f"""
        SELECT corte, store_number, family, SUM(sales) AS venta, SUM(prediccion) AS prediccion
        FROM modelo.predicciones_historicas
        WHERE etapa = 'validacion' AND corte >= '{DESDE}'
        GROUP BY corte, store_number, family
        HAVING COUNT(*) = {DIAS_VENTANA}
    """
    errores = pd.read_sql(consulta, crear_engine(), parse_dates=['corte'])
    errores = errores[~errores['corte'].isin(pd.to_datetime(VENTANAS_ESPECIALES))]
    return errores.assign(faltante=errores['venta'] - errores['prediccion'])


def calcular_margen_propio(errores):
    """Devuelve el margen en unidades de cada serie con historia suficiente: desvío de su error x factor de su familia al nivel de servicio del grupo."""
    series = errores.groupby(SERIE).agg(
        ventanas=('faltante', 'size'), desvio=('faltante', 'std'), esperada=('prediccion', 'mean')
    ).reset_index()
    series = series[(series['ventanas'] >= MINIMO_VENTANAS) & (series['desvio'] > 0)].copy()
    en_desvios = errores.merge(series[[*SERIE, 'desvio']], on=SERIE)
    en_desvios['valor'] = en_desvios['faltante'] / en_desvios['desvio']
    factores = {
        familia: valores.quantile(NIVELES[GRUPO_DE_FAMILIA.get(familia, 'resto')])
        for familia, valores in en_desvios.groupby('family')['valor']
    }
    series['margen_propio'] = series['desvio'] * series['family'].map(factores)
    return series


def armar_margenes(series, propios):
    """Devuelve una fila por serie con su margen propio o, si no tiene, el porcentaje de margen de su familia (o del grupo, si la familia no tiene ninguno)."""
    propios = propios.assign(grupo=asignar_grupo(propios['family']))

    def porcentaje(columna):
        sumas = propios.groupby(columna)[['margen_propio', 'esperada']].sum()
        return sumas['margen_propio'] / sumas['esperada']

    margenes = series.merge(propios[[*SERIE, 'margen_propio']], on=SERIE, how='left')
    margenes['grupo'] = asignar_grupo(margenes['family'])
    margenes['nivel'] = margenes['grupo'].map(NIVELES)
    de_familia = margenes['family'].map(porcentaje('family'))
    margenes['porcentaje'] = de_familia.fillna(margenes['grupo'].map(porcentaje('grupo')))
    margenes['origen'] = 'propio'
    sin_propio = margenes['margen_propio'].isna()
    margenes.loc[sin_propio, 'origen'] = 'familia'
    margenes.loc[sin_propio & de_familia.isna(), 'origen'] = 'grupo'
    return margenes[[*SERIE, 'grupo', 'nivel', 'origen', 'margen_propio', 'porcentaje']]


def guardar(margenes):
    """Reemplaza la tabla modelo.margenes. Si algo falla, queda la versión anterior."""
    esquema, nombre = TABLA.split('.')
    with crear_engine().begin() as conexion:
        conexion.execute(text(f'CREATE SCHEMA IF NOT EXISTS {esquema}'))
        margenes.to_sql(nombre, conexion, schema=esquema, if_exists='replace', index=False)
        conexion.execute(text(f'ALTER TABLE {TABLA} ADD PRIMARY KEY (store_number, family)'))
    print(f"{len(margenes)} filas guardadas en {TABLA}")


def resumir(margenes):
    """Muestra cuántas series usan cada origen y tres márgenes medios, para comparar con los notebooks."""
    print("Origen del margen: " + ", ".join(f"{origen} {n}" for origen, n in margenes['origen'].value_counts().items()))
    medios = margenes.groupby('family')['margen_propio'].mean()
    print("Margen medio por tienda: " + ", ".join(
        f"{familia} {medios[familia]:,.0f}".replace(',', '.') for familia in ['GROCERY I', 'PRODUCE', 'FROZEN FOODS']))


if __name__ == '__main__':
    todas = pd.read_sql('SELECT DISTINCT family, store_number FROM marts.mart_training_dataset', crear_engine())
    margenes = armar_margenes(todas, calcular_margen_propio(cargar_errores()))
    guardar(margenes)
    resumir(margenes)
