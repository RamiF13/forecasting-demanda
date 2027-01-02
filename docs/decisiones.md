# Decisiones

## Horizonte de pronóstico y supuestos de inventario

**Horizonte: 10 días**

Se deriva del caso de uso, no de la competencia. Los supuestos del gerente ficticio:

- **R (ciclo de revisión) = 7 días.** El gerente revisa el stock y hace el pedido una vez por semana.
- **L (lead time) = 3 días.** Demora del proveedor entre que se hace el pedido y que llega la mercadería.

El horizonte cubre el **período de protección R + L = 10 días**: el stock que se pide hoy tiene que alcanzar desde que llega (día 3) hasta que llegue el siguiente pedido (día 10), porque recién en la próxima revisión se puede corregir un faltante. Cubrir solo el lead time dejaría un hueco entre pedidos.

Ambos parámetros son supuestos ficticios explícitos del caso de uso, no datos del dataset. Van a ser configurables, no constantes hardcodeadas.

**Referencia:** la competencia original de Kaggle pedía un horizonte de 16 días (`test.csv` va del 2017-08-16 al 2017-08-31). No condiciona la decisión, se documenta como contexto.
**Nota:** si eventualmente se sube una predicción a Kaggle como chequeo externo opcional (fuera del pipeline principal), esa entrega sí debe cubrir los 16 días que pide la competencia. Es independiente del horizonte de diseño de 10 días.

## Tratamiento de series con ceros crónicos

**Hallazgo:** de las 1782 series (tienda x familia), 173 tienen más del 90% de sus días con venta cero. No están repartidas al azar: se concentran en familias de baja rotación.

| Familia | Series con 90%+ ceros |
|---|---|
| BOOKS | 52 |
| BABY CARE | 43 |
| LAWN AND GARDEN | 16 |
| SCHOOL AND OFFICE SUPPLIES | 14 |
| LADIESWEAR | 14 |
| HOME APPLIANCES | 4 |
| Resto (cola de familias con 1-3) | ~30 |

**Decisión:** las 173 series se excluyen del entrenamiento del modelo de ML. Una serie que es 90%+ ceros no tiene un patrón aprendible, y meterla ensucia las métricas globales sin aportar valor. El modelo principal se concentra en las ~1600 series con señal real.

**Importante:** excluidas del *entrenamiento* no significa excluidas del *output*. El gerente puede pedir reposición de esas familias igual. Para ellas, la sugerencia sale de una regla simple (promedio histórico o mínimo de reposición), no del modelo. El pipeline cubre las 1782 series, modeladas de dos formas distintas.

**Fuera de alcance:** existen métodos específicos para modelar demanda intermitente (Croston), cuales no se priorizaron en este proyecto. El caso de uso está centrado en reposición eficiente de las familias de alta rotación, que concentran el volumen de negocio del gerente ficticio. Invertir el mismo esfuerzo de un segundo modelo en familias que casi no se venden no aporta valor proporcional. Se menciona como posible extensión futura.


### Limitación conocida: selección con información del período completo

**Qué:** el criterio del 90% de días en cero se calculó sobre todo el período 2013-2017, y con esa lista fija se excluyen las 173 series del entrenamiento.

**Por qué importa:** en el backtesting, cada corte simula un momento del pasado. Pero la lista de series excluidas se armó mirando también datos posteriores a ese momento. Una serie que vendía bien al principio y después dejó de vender quedaría excluida en un corte donde todavía no había forma de saberlo.

**Magnitud:** afecta qué series se evalúan en cada corte, no lo que aprende el modelo. Se espera un efecto chico, ya que la mayoría de estas series son de baja rotación durante todo el período.

**En producción no aplica:** cuando el pipeline corra, el criterio se calcula con la historia disponible hasta ese día, que es información legítima.

**Posible solución:** recalcular el criterio dentro de cada corte del backtesting, usando solo los datos anteriores a ese corte. Se evalúa al diseñar el esquema walk-forward.

### Revisión: proporción de ceros sin contar los ceros falsos

Al detectar los ceros falsos (ver `datos.md`), se vio que el criterio del 90% los contaba como ceros reales. Una serie que vende todos los días pero tiene años previos a su lanzamiento quedaba excluida como si casi no vendiera.

**Cambio:** la proporción de ceros de cada serie se calcula solo sobre sus días reales, sin contar las filas marcadas como cero falso. El umbral del 90% no cambia.

**Resultado:** de las 173 series excluidas, 107 pasan a entrar al modelo y 66 siguen excluidas. Ninguna de las que entraban queda afuera.

- La mayoría de las 107 son series chicas (la mitad vendió 266 unidades o menos en toda su historia), de familias como `BABY CARE`, `BOOKS` y `SCHOOL AND OFFICE SUPPLIES`.
- El caso que motivó el cambio es la **tienda 52**, que abrió el 20 de abril de 2017. Con 118 días de vida en un período de más de 4 años, todas sus familias superaban el 90% de ceros y la tienda quedaba excluida entera, incluidas series como `GROCERY I` (736.213 unidades vendidas, prácticamente sin días en cero). Con el criterio anterior, el sistema no habría generado pronósticos para una tienda abierta durante el test.

**Efecto sobre las series que ya entraban:** sobre las 1.609 series originales, el WMAPE pasó de 17,10% a 17,02%. Sumar las nuevas no las perjudicó.

**Implementación:** `src/filtrar_entrenamiento.py`.

## Ventana de validación temporal

En series temporales no se puede mezclar entrenamiento y evaluación al azar: si el modelo ve datos posteriores a lo que predice, hay filtración de información (predice el pasado sabiendo el futuro). La validación tiene que respetar la cronología.

**Esquema elegido: walk-forward (ventana expansiva).**

Se entrena con todos los datos hasta una fecha de corte, se predice el tramo siguiente (10 días, el horizonte definido), se evalúa el error, y se avanza el corte. Cada evaluación usa solo datos anteriores al período que predice.

**Cobertura estacional.** Los cortes se ubican en distintas épocas del año a lo largo del período (2013-2017), no en un solo momento. Así se verifica que el modelo generaliza a cualquier mes o estación, y no que acertó bien en un único período que resultó fácil.

**Test final reservado.** Los últimos meses de 2017 se apartan como conjunto de test intocable. Se evalúan una sola vez, al final del proyecto, y no se reajusta el modelo después de mirarlos. Los cortes intermedios sirven para elegir y afinar el modelo; el test final mide el desempeño real sobre datos nunca vistos.

**Descartado:** sacar meses sueltos del medio de la serie como validación. Rompe la cronología (el modelo entrenaría con datos posteriores al hueco) y además parte las features de lags y medias móviles alrededor del agujero.

### Fechas concretas del esquema

**Definición de corte.** El corte es el primer día que se predice. Para cada corte se entrena con todas las fechas anteriores (`date < corte`) y se valida sobre el corte y los 9 días siguientes. Se usa la convención de incluir el inicio y excluir el final para evitar errores de un día en los bordes.

**Test final:** del 2017-06-07 al 2017-08-15, 7 ventanas de 10 días (70 días). Las ventanas se cuentan hacia atrás desde el último día de datos, para que no queden ventanas incompletas. Se eligió 7 como equilibrio: con pocas ventanas el resultado depende de si esos días fueron fáciles o difíciles; con muchas se le quita demasiada historia reciente al entrenamiento.

**Primer corte:** 2014-02-07. Se exigen 12 meses de historia desde el inicio del dataset filtrado (2013-02-07), para que el modelo haya visto cada mes del año al menos una vez antes de predecir.

**Último corte:** 2017-05-28. Su ventana de validación termina el 2017-06-06, el día anterior al inicio del test, sin superponerse.

**10 cortes con separación pareja** (cada 134 días). Como 134 días no divide al año, cada corte cae en un mes distinto, diciembre incluido. Se descartó una separación que se fuera achicando hacia el final (saltos de 6, 4 y 3 meses): como esos saltos dividen al año, los cortes volvían siempre al mismo mes (febrero aparecía 4 veces y diciembre ninguna) y dejaban sin evaluar el período más reciente.

**Implementación:** `src/generar_cortes.py` calcula los cortes y el inicio del test; `src/separar_corte.py` divide los datos para un corte dado.


## Métrica de evaluación

**Métrica principal: WMAPE (Weighted Mean Absolute Percentage Error).**

Se elige WMAPE por tres razones, todas ligadas a las características del dataset:

- **Robusta a los ceros.** MAPE clásico divide por el valor real de cada día, y explota cuando ese valor es cero, algo frecuente incluso en las series que no se excluyeron. WMAPE suma los errores absolutos y los divide por la suma total de ventas reales, que nunca es cero, así que no se rompe.
- **Comparable entre escalas.** Las familias tienen volúmenes muy distintos (GROCERY vende miles, SEAFOOD vende decenas). Un error absoluto medio (MAE) estaría dominado por las familias grandes. WMAPE da un porcentaje interpretable y comparable entre series de cualquier escala.
- **Estándar del rubro.** Es la métrica habitual en forecasting de demanda retail.

Se descartan MAPE (explota con ceros), MAE y RMSE (sensibles a la escala, un error de 8 unidades pesa igual en una familia que vende 10 que en una que vende 5000).

**Métrica de control: bias (sesgo del pronóstico).**

WMAPE mide la magnitud del error, no su dirección. Un modelo puede tener buen WMAPE y aun así quedarse corto de forma sistemática. De hecho, WMAPE por sí sola puede premiar a un modelo que subestima, porque predecir bajo reduce el error absoluto en series con muchos ceros.

Como criterio de negocio se prioriza la disponibilidad: es preferible pasarse (sobrestock, con su costo de inventario) antes que quedarse corto (quiebre y venta perdida). Por eso se mide el bias como control: la suma de los errores con signo (predicción menos real), dividida por el total de ventas reales, para expresarlo como porcentaje comparable entre cortes, igual que WMAPE. Un bias negativo indica que el modelo subestima de forma sistemática, lo que hay que evitar.

El modelo se elige por WMAPE; el bias verifica que el modelo elegido no viole la preferencia de disponibilidad. No se usa una segunda métrica de magnitud (MAE, RMSE) porque medirían lo mismo que WMAPE con peores propiedades ante ceros; bias no es redundante porque mide dirección, no tamaño.

## Baselines

Antes de entrenar cualquier modelo de ML, se definen baselines triviales. Su función no es competir, sino dar una vara de referencia: un WMAPE del modelo final solo significa algo comparado contra lo que se obtiene sin ningún modelo. Si el pipeline con features y ML no supera a una regla trivial por un margen que justifique su complejidad, el modelo no se justifica.

**Baseline 0 (naive simple):** predecir que las ventas de mañana serán iguales a las de hoy. El más básico posible.

**Baseline 1 (naive estacional):** predecir que las ventas de un día serán iguales a las del mismo día de la semana anterior. Captura la estacionalidad semanal, fuerte en retail. Es la vara principal que el modelo debe superar.

Ambos se miden con WMAPE, igual que el modelo, para que la comparación sea directa. La progresión naive simple -> naive estacional -> modelo de ML permite mostrar que cada capa de sofisticación aporta una mejora medible.

### Resultados del primer modelo sobre los 10 cortes

> Resultados con el universo de 1.609 series. Los vigentes están en "Resultados con el universo de 1.716 series".

Primer modelo: LightGBM con valores por defecto (semilla 13), sin lag_7, predicciones negativas llevadas a 0.

| Modelo | WMAPE promedio | Bias promedio | Bias absoluto promedio |
|---|---|---|---|
| Naive simple | 32,9% | +0,1% | 18,3% |
| Naive estacional (vara) | 21,1% | -1,0% | 7,8% |
| **LightGBM** | **17,9%** | **+0,9%** | **4,2%** |

**Supera la vara:** 3,2 puntos menos de WMAPE que el naive estacional (un 15% menos de error relativo), y le gana en 8 de los 10 cortes. Pierde en 2014-02-07 (31,1% contra 24,8%), el corte con menos historia (un año), y en 2017-01-14 (19,8% contra 12,0%).

**El sesgo es chico de verdad:** a diferencia de los baselines, el bias bajo no es una compensación entre cortes. Salvo el primer corte (+17,7%), se mantiene entre -6,1% y +3,8%.

**Reproducibilidad: el orden de las filas importa.** La primera versión de `cargar_mart` leía el mart sin `ORDER BY`, y Postgres no garantiza el orden de las filas. Los baselines no dependen del orden, pero LightGBM sí (los bins de cada feature se arman a partir de una muestra de filas por posición), así que el mismo código daba resultados distintos en cada sesión (17,7% y 17,8% en corridas previas). Se agregó `ORDER BY date, store_number, family` a la consulta y se verificó que dos corridas con el kernel reiniciado dan resultados idénticos. Los números de esta sección corresponden a la versión ordenada. La comparación anterior entre semillas (13 y 42) quedó invalidada, porque se hizo sin orden fijo y no se puede separar el efecto de la semilla del efecto del orden.

**Preguntas abiertas para el análisis de errores (7.9):**
- Predicciones negativas: en el primer corte, el 9,4% de las predicciones salieron negativas (mínimo -2,8). Candidato: un objetivo como tweedie o poisson.
- Por qué pierde en 2017-01-14, un corte con mucha historia donde el naive estacional anduvo muy bien.
- Los últimos tres cortes tienen bias negativo (-6,1%, -3,8%, -3,0%): verificar si es una tendencia a quedarse corto.

**Implementación:** `src/modelo.py` (`lightgbm_default`).

### Resultados con el universo de 1.716 series (vara actual)

Mismo modelo y misma validación que la sección anterior, con el filtro de series corregido (ver "Revisión: proporción de ceros sin contar los ceros falsos").

| Modelo | WMAPE promedio | Bias promedio | Bias absoluto promedio |
|---|---|---|---|
| Naive simple | 32,9% | +0,1% | 18,3% |
| Naive estacional | 21,0% | -1,1% | 7,6% |
| **LightGBM** | **17,0%** | **+0,1%** | **3,5%** |

**Contra la vara:** 4,0 puntos menos de WMAPE que el naive estacional (un 19% menos de error relativo). Gana en 9 de los 10 cortes; solo pierde en 2017-01-14 (20,2% contra 12,0%), por los lags que miran las fiestas de diciembre (ver "Análisis de errores: corte 2017-01-14").

### Resultados sin ceros falsos (vara actual)

LightGBM con valores por defecto (semilla 13), sin lag_7, entrenado sin las filas marcadas como cero falso y evaluado sobre la validación sin esas filas. Es la referencia contra la que se compara cualquier cambio posterior.

| Modelo | WMAPE promedio | Bias promedio | Bias absoluto promedio |
|---|---|---|---|
| Naive simple | 32,9% | +0,1% | 18,3% |
| Naive estacional | 21,0% | -1,1% | 7,6% |
| **LightGBM** | **17,1%** | **-0,3%** | **3,6%** |

**Qué cambió respecto del primer modelo:** el WMAPE bajó de 17,9% a 17,1%. Casi toda la mejora está en el primer corte (2014-02-07), que pasó de 31,1% a 24,4%: es el corte con más ceros falsos en su historia de entrenamiento. Los naive casi no cambian, porque solo se modificó su validación en los cortes tempranos.

**Contra la vara:** 3,9 puntos menos de WMAPE que el naive estacional (un 19% menos de error relativo). Gana en 8 de los 10 cortes y pierde en 2014-02-07 (24,4% contra 23,5%) y en 2017-01-14 (20,1% contra 12,0%).

**Sesgo:** salvo el primer corte (+10,0%), se mantiene entre -6,5% y +4,7%. Los últimos tres cortes siguen con bias negativo (-6,5%, -3,7%, -2,9%). Es el efecto de la tendencia creciente de las ventas sumado a que los árboles no extrapolan, documentado en el análisis de errores.

**Implementación:** `src/modelo.py` (`lightgbm_default`) y `src/separar_corte.py`.

## Modelo: LightGBM

**Familia elegida: árboles con gradient boosting.** Se combinan cientos de árboles en secuencia, donde cada uno corrige los errores de los anteriores. Se descartó un árbol de decisión único porque tiende a sobreajustar.

**Por qué no un modelo lineal:** necesitaría one-hot encoding de tienda, familia y día de la semana, transformar onpromotion por su sesgo (80% de ceros, cola hasta 741), y no capta interacciones por sí solo (por ejemplo, que el domingo pesa distinto según la familia). Los árboles resuelven las tres cosas sin transformaciones.

**Por qué LightGBM y no XGBoost, CatBoost o Random Forest:** entre los modelos de boosting la diferencia de precisión esperada es chica. Lo que define la elección es la velocidad: el modelo se entrena una vez por corte (10 por experimento) y en varios experimentos, y LightGBM es el más rápido con 2,6 millones de filas. Random Forest se descartó porque entrena los árboles en paralelo y no en secuencia, y suele rendir por debajo del boosting en este tipo de problema.

**Consecuencias para las features:**
- Tienda, familia y día de la semana van como variables categóricas nativas, sin one-hot.
- onpromotion va cruda: un árbol solo usa el orden de los valores, así que una transformación logarítmica no cambiaría sus cortes. Esto cierra lo que había quedado pendiente en la sección de onpromotion.

**Limitación conocida: no extrapola.** La predicción de un árbol es el promedio de ventas del entrenamiento que cayeron en la misma hoja, así que no puede superar el máximo visto. Se mitiga porque los lags ubican cada serie en su nivel y el entrenamiento cubre 1609 series de tamaños muy distintos. Si el análisis de errores mostrara que es un problema, la alternativa es predecir el cambio respecto del lag en vez de la venta.

### Resultados del primer modelo sobre los 10 cortes

Primer modelo: LightGBM con valores por defecto (semilla 13), sin lag_7, predicciones negativas llevadas a 0.

| Modelo | WMAPE promedio | Bias promedio | Bias absoluto promedio |
|---|---|---|---|
| Naive simple | 32,9% | +0,1% | 18,3% |
| Naive estacional (vara) | 21,1% | -1,0% | 7,8% |
| **LightGBM** | **17,8%** | **+1,0%** | **4,2%** |

**Supera la vara:** 3,3 puntos menos de WMAPE que el naive estacional (un 16% menos de error relativo), y le gana en 8 de los 10 cortes. Pierde en 2014-02-07 (31,0% contra 24,8%), el corte con menos historia (un año), y en 2017-01-14 (19,7% contra 12,0%).

**El sesgo es chico de verdad:** a diferencia de los baselines, el bias bajo no es una compensación entre cortes. Salvo el primer corte (+18,9%), se mantiene entre -6,6% y +3,7%.

**La semilla mueve los resultados por corte.** Con semilla 42 el primer corte dio 29,1% y con 13 dio 31,0%; el promedio pasó de 17,7% a 17,8%. Al comparar experimentos se mira el promedio de los 10 cortes, no diferencias chicas en un corte.

**Preguntas abiertas para el análisis de errores (7.9):**
- Predicciones negativas: en el primer corte, cerca del 10% de las predicciones salieron negativas (mínimo -139). Candidato: un objetivo como tweedie o poisson.
- Por qué pierde en 2017-01-14, un corte con mucha historia donde el naive estacional anduvo muy bien.
- Los últimos tres cortes tienen bias negativo (-6,6%, -2,8%, -2,7%): verificar si es una tendencia a quedarse corto.

**Implementación:** `src/modelo.py` (`lightgbm_default`).

### Decisión: uno o dos modelos (lag_7)

lag_7 solo es válido para predecir los días 1 a 7 del horizonte (ver la sección de lags). Se evaluó si conviene un modelo único sin lag_7 para los 10 días, o dos modelos: uno con lag_7 para los días 1 a 7 y otro sin lag_7 para los días 8 a 10.

**Cómo se comparó.** En la opción de dos modelos, el de los días 8 a 10 es idéntico al modelo único (mismas features, mismos datos, misma semilla), así que en esos días las predicciones coinciden. La comparación se hace solo sobre los días 1 a 7, con el WMAPE de esos días en cada corte. El WMAPE de 10 días del modelo con lag_7 no se usa: en los días 8 a 10, lag_7 toma ventas reales de la propia validación.

| Modelo | WMAPE días 1 a 7 (promedio de 10 cortes) |
|---|---|
| Naive estacional | 22,1% |
| LightGBM sin lag_7 | 18,4% |
| **LightGBM con lag_7** | **17,7%** |

**Resultado por corte.** Con lag_7 gana claro en 5 cortes, empata en 3 (diferencias menores a 0,1 puntos) y pierde en 2: 2014-06-21 (+1,9 puntos) y 2016-04-21 (+7,6 puntos, de 23,4% a 31,0%).

**La pérdida grande tiene causa externa.** El 16/04/2016 hubo un terremoto en Manabí. Las ventas de los días siguientes se dispararon (el lunes 18 se vendió el doble que el lunes anterior) y para el 25 ya habían vuelto a su nivel normal. lag_7 copió la semana del pico a una semana normal y el modelo sobreestimó.

**Decisión inicial: dos modelos.** Días 1 a 7 con lag_7, días 8 a 10 sin lag_7. La mejora es consistente en los cortes sin shocks, y la pérdida de 2016-04-21 se explica por un evento puntual.

**Limitación conocida.** Cuando la semana previa a la predicción es anómala (un shock, un evento fuera de lo común), el modelo con lag_7 arrastra esa anomalía y amplifica el error. En términos de negocio, después de un pico el gerente pediría de más. Se revisa en el análisis de errores.

**Implementación:** parámetro `con_lag7` en `separar_X_y` (`src/features.py`) y en `lightgbm_default` (`src/modelo.py`), con `False` por defecto.

### Revisión: modelo único sin lag_7

La comparación anterior se hizo con los ceros falsos todavía en los datos (ver `datos.md`, sección "Ceros falsos en train.csv"). Al excluirlos del cálculo de lags y medias, del entrenamiento y de la validación, se repitió la comparación sobre los días 1 a 7.

| Modelo | WMAPE días 1 a 7 (promedio de 10 cortes) |
|---|---|
| Naive estacional | 22,0% |
| LightGBM sin lag_7 | 17,50% |
| LightGBM con lag_7 | 17,44% |

**La ventaja de lag_7 casi desaparece:** pasa de 0,7 puntos a 0,06. Corte por corte, con lag_7 gana claro en 5 cortes (2017-01-14 por 6,6 puntos), empata en 2 y pierde en 3, entre ellos 2016-04-21 por 9,3 puntos (el corte del terremoto).

**Hipótesis (no verificada):** parte de la ventaja original venía de los ceros falsos. lag_7 se recuperaba más rápido después de un apagón porque miraba la semana anterior, mientras los lags más largos todavía arrastraban ceros. Con lags que ignoran los ceros falsos, esa ventaja deja de existir.

**Decisión: modelo único sin lag_7.** Una mejora promedio de 0,06 puntos no justifica mantener dos modelos (doble entrenamiento, más código y más puntos de falla), y además se elimina la sensibilidad a semanas anómalas. Se descartó volver a calcular lag_7 con los ceros falsos: le enseñaría al modelo a predecir de menos justo después de cada apagón, imitando un artefacto del dato y no la demanda.

**Queda abierto:** si en la etapa de features alguna feature nueva le devuelve ventaja a lag_7, se vuelve a evaluar. El parámetro `con_lag7` se mantiene en el código para poder repetir la comparación.

**Con el universo de 1.716 series:** la ventaja de lag_7 en los días 1 a 7 pasa a 0,27 puntos (17,44% contra 17,17%), con el mismo patrón por corte: gana por 6,7 puntos en 2017-01-14 y pierde por 7,7 en 2016-04-21. En el WMAPE total del sistema, la mejora se diluye a unos 0,2 puntos. Se mantiene el modelo único.

**Criterio para volver a dos modelos:** con las features finales, lag_7 tiene que mejorar el WMAPE total del sistema en al menos 0,5 puntos. Por debajo de eso, la complejidad de mantener dos modelos no compensa. Se espera que el lag de 364 días reduzca la ventaja actual, ya que la mayor ganancia de lag_7 está en el corte afectado por las fiestas de diciembre.

### Análisis de errores: corte 2017-01-14

Es el corte donde LightGBM pierde por más contra la vara: 20,1% de WMAPE contra 12,0% del naive estacional, en un corte con mucha historia.

**Causa:** la validación va del 14 al 23 de enero. Los lags (14, 21 y 28 días) y las medias móviles que usa el modelo miran entre el 8 de diciembre y el 4 de enero, o sea las fiestas de fin de año. El naive estacional copia la semana del 7 al 13 de enero, que ya es un enero normal.

El efecto depende de la familia:

| Familia | WMAPE LightGBM | WMAPE naive estacional | Bias LightGBM |
|---|---|---|---|
| `LIQUOR,WINE,BEER` | 76,1% | 29,8% | +67,7% |
| `FROZEN FOODS` | 63,5% | 21,6% | +51,4% |
| `BEVERAGES` | 20,4% | 11,7% | -11,1% |
| `BREAD/BAKERY` | 20,0% | 10,1% | -11,3% |
| `GROCERY I` | 17,3% | 10,1% | -4,1% |

- En las familias que se disparan en las fiestas (bebidas alcohólicas, congelados), el modelo arrastra el pico de diciembre a enero y se pasa por mucho.
- En las familias de consumo diario se queda corto. La causa no está verificada: puede ser la tendencia creciente o los días cerrados y atípicos de las fiestas dentro de las ventanas.
- Los dos efectos se compensan en parte: el bias total del corte es de -3,7%.

**Candidatas para corregirlo (etapa de features):** un lag de 364 días, que compara con la misma época del año anterior, y un lag de 60 días, que en enero mira un período sin fiestas.

### Objetivo de LightGBM

Se compararon tres funciones de pérdida sobre los 10 cortes, con el resto igual:

| Objetivo | WMAPE | Bias |
|---|---|---|
| `regression` (por defecto) | 17,1% | -0,3% |
| `poisson` | 17,4% | -1,4% |
| `tweedie` | 16,4% | -3,4% |

- **`poisson`** queda descartado: es peor en las dos métricas.
- **`tweedie`** baja el WMAPE 0,7 puntos, pero la ganancia sale casi entera de dos cortes atípicos (2014-02-07, con poca historia, y 2016-04-21, el del terremoto) y pierde 3,5 puntos en 2015-07-28. Además corre las predicciones unos 3 puntos para abajo: el bias pasa a -3,4%, y en algunos cortes llega a -8%. Quedarse corto es el error más caro para el gerente, porque implica quedarse sin stock.

**Decisión:** se mantiene `regression` como base. `tweedie` no se descarta: pasa a la etapa de ajuste de parámetros, junto con su `tweedie_variance_power` (por defecto 1,5). Durante la etapa de features, cada feature se evalúa con los dos objetivos.

**Implementación:** parámetro `objetivo` en `lightgbm_default` (`src/modelo.py`), con `'regression'` por defecto.

### Revisión: cambio a tweedie con variance power 1,3

Durante las pruebas de features, `tweedie` mejoró más que `regression` en casi todas las rondas. Si las features se seguían aceptando o descartando según `regression`, se corría el riesgo de tirar justo las que le sirven al objetivo que mejor rinde. Por eso se adelantó la prueba de `tweedie_variance_power`, que estaba prevista para el ajuste de parámetros. Se hizo sobre la base con `lag_364`:

| Objetivo | WMAPE | Bias |
|---|---|---|
| `regression` | 16,47% | -0,48% |
| `tweedie` 1,1 | 16,02% | -3,19% |
| **`tweedie` 1,3** | **15,57%** | **-1,80%** |
| `tweedie` 1,5 (por defecto) | 15,77% | -2,40% |
| `tweedie` 1,7 | 16,51% | -3,31% |
| `tweedie` 1,9 | 17,62% | -4,17% |

**Decisión:** `tweedie` con variance power 1,3 pasa a ser el objetivo principal. Es el mejor valor en las dos métricas entre los de `tweedie`, y baja el WMAPE 0,9 puntos respecto de `regression`.

**El costo es el bias:** -1,80% contra -0,48%. Se acepta porque son errores de naturaleza distinta. El bias es sistemático (se sabe para qué lado va y cuánto), así que se puede corregir. La parte aleatoria del error no se puede corregir, y es la que define el stock de seguridad.

**Cómo se resolvió:** no se corrige la predicción. El margen del pedido se calcula con el error del total de 10 días sin descontarle el promedio, así que ya incluye el bias habitual. Corregirlo aparte sería contarlo dos veces. El resultado está en "Resultado del test del margen".

`regression` se sigue evaluando en cada prueba, como referencia.

**Implementación:** diccionario `CONFIGS` en `notebooks/04_features.ipynb` y parámetro `params` en `lightgbm_default` (`src/modelo.py`).

## Supuestos de inventario

El pronóstico de demanda no es directamente una cantidad a pedir. Para traducir uno en otro se declaran supuestos explícitos del caso ficticio, todos configurables:

| Parámetro | Valor por defecto | ¿Qué es? |
|---|---|---|
| R (ciclo de revisión) | 7 días | Cada cuánto el gerente revisa el stock y pide |
| L (lead time) | 3 días | Demora del proveedor entre pedido y entrega |
| Nivel de servicio | 95% | Probabilidad objetivo de no quedar sin stock durante el período de protección |

**Nivel de servicio configurable.** Se deja como parámetro para que la decisión de riesgo quede en manos del gerente, no cableada en el código. El 95% es el estándar de retail de consumo. Un nivel más alto reduce el riesgo de quiebre pero aumenta el stock de seguridad (más capital inmovilizado); uno más bajo, lo inverso. El sistema mostrará cómo cambia la cantidad sugerida entre 90%, 95% y 99% (análisis de sensibilidad).

**¿Cómo entra en el cálculo?** El nivel de servicio se traduce en un factor z (95% -> z ≈ 1.65, 99% -> z ≈ 2.33), que multiplica la desviación del error de pronóstico para dar el stock de seguridad. Cuanto más alto el nivel de servicio, más grande el z, más colchón.

**Conexión con el modelo.** La desviación que alimenta el stock de seguridad no es la de la demanda, sino la del error de pronóstico del modelo (sus residuos en backtesting). Un modelo más preciso genera menos stock de seguridad a igual nivel de servicio, es decir, menos capital inmovilizado. Ahí se traduce la calidad del forecast en valor de negocio.

**Stock actual.** No se simula: es un input del usuario. En la interfaz, el gerente informa cuánto stock tiene, y el sistema calcula cuánto pedir. Así se evita fabricar una tabla de inventario ficticia y se refleja el flujo real de una consulta de reposición sin integración con ERP.

## Objetivo final verificable

Cada 7 días, un pipeline orquestado corre de punta a punta sin intervención manual y publica, para las 1782 combinaciones tienda x familia (1609 con modelo de ML, 173 de baja rotación con regla simple), la demanda proyectada a 10 días y la cantidad sugerida de reposición bajo supuestos explícitos de lead time y nivel de servicio, con WMAPE mejor que naive estacional validado en backtesting temporal, consultable en una interfaz web desplegada (a definir al construir la interfaz)


## Carga cruda (capa raw)

### Destino
Los siete CSV se cargan en PostgreSQL 17, corriendo en un contenedor Docker con volumen persistente. La versión se fija de forma explícita (postgres:17) para que el entorno sea reproducible en el tiempo.

Se descartó SQLite pese a su simplicidad, porque bloquea el archivo completo en cada escritura (un solo escritor a la vez), lo que genera conflictos con la orquestación en paralelo prevista con Airflow. PostgreSQL maneja escrituras concurrentes sin ese problema. Como beneficio secundario, incorpora Docker y Postgres al stack, ambos estándar en entornos de datos reales.

### Origen de los datos
Los CSV crudos no se versionan en el repositorio: train.csv pesa ~116 MB, por encima del límite de 100 MB por archivo de GitHub. Se obtienen mediante la API de Kaggle; el procedimiento se documenta en el README. La exclusión es por tamaño: son datos públicos de Kaggle, sin restricción de licencia que impida compartirlos.

### Principio de la capa cruda
La capa raw es copia fiel del origen: no se transforma, ni limpia nada. Las fechas se guardan como texto tal como vienen en el CSV; la conversión a tipos de fecha es trabajo de la capa de staging. Esto preserva la capacidad de auditar contra la fuente y evita enterrar errores de transformación en la carga.

### Reproducibilidad
El script se puede reejecutar sin efectos colaterales: cada tabla se recrea desde cero (if_exists='replace'), dejando siempre un estado idéntico al CSV, sin duplicados ni residuos de corridas previas.

### Rendimiento
La carga masiva usa el comando COPY nativo de PostgreSQL en lugar de inserciones fila por fila. La estructura de cada tabla se crea con to_sql sobre un DataFrame vacío (para inferir tipos), y los datos se cargan por COPY desde un buffer en memoria. Con COPY, la carga de train (3M de filas) pasa de demorar minutos a tomar ~16 segundos.

### Credenciales
Las credenciales de conexión viven en un archivo .env excluido del repositorio, nunca hardcodeadas en el código.

## Capa de staging con DBT

### ¿Qué se hizo?: 
Se creó una capa de staging con DBT (materializada como vistas) que toma las 7 tablas crudas del schema public y produce 7 modelos stg_* en el schema staging. Las transformaciones aplicadas son de limpieza estructural únicamente: casteo de tipos (date de texto a tipo fecha real) y renombrado de columnas (dcoilwtico a oil_price, store_nbr a store_number).

### Decisión: 
Qué transforma staging y qué no. La capa de staging se limita a limpieza estructural (tipos y nombres). Deliberadamente NO hace imputación ni relleno de huecos: por ejemplo, los 43 nulos de oil_price y las fechas faltantes de fin de semana quedan sin tocar. El motivo es que la imputación es una decisión de modelado, no de limpieza, y mezclarla en staging rompería la trazabilidad. Staging debe ser una imagen fiel de la fuente, con los tipos corregidos: cualquiera que compare una tabla cruda con su stg_ correspondiente debe ver los mismos datos, solo que bien tipados y nombrados. El relleno de huecos (forward fill del oil, reindexado del calendario), donde es una decisión explícita y documentada.

### Decisión:
incluir los artefactos de Kaggle. Se construyeron modelos de staging y tests también para test y sample_submission, que son artefactos del formato de competencia de Kaggle y no datos operativos del caso de uso. Se los mantuvo para dejar abierta la opción de generar una submission de Kaggle más adelante, sin tener que volver a tocar la capa de staging.

### Tests: 
se declararon 32 tests de calidad de datos sobre los modelos de staging usando tests genéricos de DBT (not_null, unique) y dbt_utils.unique_combination_of_columns para las claves primarias compuestas. Los tests codifican las claves y restricciones halladas en la auditoría inicial de los datos (por ejemplo, la PK compuesta date + store_number + family de stg_train). Nota: oil_price no lleva test not_null porque sus 43 nulos son esperados y forman parte de la fuente.

## Correciones

### Se eliminó la columna id de stg_train.
Originalmente se mantuvo en staging como parte de la limpieza estructural sin cuestionarla. Al diseñar la reconstrucción del calendario (agregar filas para los 4 días de Navidad ausentes), se identificó que id no tiene forma de generarse con un valor coherente para esas filas sintéticas: es un correlativo de fila propio del CSV de origen. No cumplía ninguna función y complicaba la construcción de filas nuevas. A diferencia de stg_test y stg_sample_submission, donde id sí se mantiene porque es la clave para emparejar predicciones con filas al armar una submission de Kaggle.

## Feature "work_day", día laborable por tienda

> **Sección histórica.** Esta definición tenía un error: tomaba los feriados como días cerrados, y las tiendas abren en casi todos. La definición vigente está en "Corrección de los días cerrados".

Se construyó la feature work_day (booleana) en el modelo int_work_day, que indica si una tienda operó comercialmente en una fecha dada. Responde únicamente la pregunta "¿abrieron las tiendas?".

Fuente y cruce. La feature surge de cruzar el panel (int_train_full) con stg_holidays_events, usando stg_stores como puente para resolver la geografía. El match con un feriado depende de su locale: los National aplican a todas las tiendas, los Regional solo a las tiendas cuyo state coincide con el locale_name, los Local solo a las tiendas cuya city coincide. Se verificó que todos los locale_name de feriados Local y Regional matchean contra city y state de stores respectivamente (ningún feriado queda huérfano).

Lógica de cierre por tipo de feriado. Un día NO se trabaja (false) solo si hay un feriado que implica cierre real. La clasificación por type:

Holiday con transferred = false -> cierra
Holiday con transferred = true -> NO cierra (el feriado se trasladó a otra fecha, el día original quedó laborable)
Transfer, Bridge -> cierran
Work Day, Event -> NO cierran (son días laborables pese a figurar en la tabla de feriados)
Additional -> NO cierra

Decisión sobre Additional. Los Additional son días marcados alrededor de un feriado principal ("Navidad-4" a "Navidad-1", "Navidad+1" y vísperas del Día de la Madre o Año Nuevo). Aunque figuran en el calendario oficial de feriados, para un supermercado son días de alta actividad comercial, no de cierre (la semana previa a Navidad es usualmente un pico de ventas).

Colapso de múltiples feriados. Como un mismo día-tienda puede tener varios feriados simultáneos (un National y un Local), se agrupa por date, store_number, family y se colapsa con BOOL_AND sobre la condición de "día trabajado". El día se considera trabajado solo si todos los feriados aplicables son laborables, si al menos uno implica cierre, el día no se trabaja.

## Features de calendario: int_calendar

Se creó el modelo int_calendar, una tabla de dimensión de fecha con una fila por cada día (1688 filas, correspondientes a las fechas distintas del panel).
Contiene features derivadas de la fecha:

month_number: número de mes (1-12), captura estacionalidad anual.
day_of_month: día del mes (1-31), captura posibles efectos de cobro.
week_day: nombre del día de la semana en inglés (Monday-Sunday), captura el patrón semanal de compra. Cuenta con un test de accepted_values con los siete días en inglés, que detecta si el TRIM deja de funcionar o si cambia el idioma de la base.

### Granularidad
El modelo "int_calendar" tiene granularidad de fecha (una fila por día). Las features de calendario dependen únicamente de la fecha, no de la tienda ni la familia, así que calcularlas una sola vez por día (sobre las fechas distintas, no sobre las 3M de filas del panel) evita recalcular lo mismo 1782 veces. Se une al panel por fecha en el ensamblado final del mart.

### Decisión:
Se descartó la feature de estación. Se evaluó incluir una feature de estación del año y se descartó por dos razones: es redundante con month_number (la estación se deriva del mes), y porque Ecuador, al estar sobre la línea ecuatorial, no tiene estaciones marcadas como lo son en otras latitudes. Imponer las cuatro estaciones clásicas sería una categoría que no corresponde a la realidad del país al cual pertenece este modelo.

Nota sobre week_day. Se guarda como texto (nombre del día) en lugar de número. El nombre se limpia con TRIM para eliminar el padding de espacios que agrega TO_CHAR en Postgres. El tratamamiento de la misma en el modelo se tratará en la etapa del modelado.

## Feature onpromotion

Se analizó la columna onpromotion del panel para decidir si requería alguna transformación. La columna es un conteo, indica cuántos ítems de esa familia estaban en promoción ese día en esa tienda. Toma valores desde 0 hasta 741, con promedio 2.6 y con el 80% de las filas en 0 (2.396.687 de 3.008.016).

Es una distribución fuertemente sesgada: un pico enorme en cero y una cola larga de valores altos, concentrados en familias de alta rotación con muchas promociones.

### Decisión
Se deja la columna cruda, sin transformar. El tratamiento del sesgo corresponde a la etapa de modelado, del mismo modo que el encoding de las variables categóricas. La capa intermedia conserva el dato limpio y crudo; cómo se transforma para el algoritmo se decide según el modelo elegido.

## Feature de petróleo: int_oil

Se creó el modelo int_oil, que expone el precio diario del petróleo (oil_price_filled) con una fila por cada fecha del período (1688), sin nulos. El petróleo es una variable exógena relevante para Ecuador, país productor de petróleo, donde el precio del crudo afecta la economía y el consumo.

### Problema a resolver
La tabla cruda de oil tiene dos tipos de huecos: 43 nulos en fechas que existen, y fechas directamente faltantes (los fines de semana y feriados de mercado, cuando el petróleo no cotiza). Como el panel de ventas tiene todas las fechas (las tiendas abren igual los fines de semana), se busca asignar un valor a cada día.

### Método de imputación:
Se utilizó el método forward fill. Los huecos se rellenan con el último precio conocido (last observation carried forward), un precio persiste hasta que cambia: si el viernes cerró en 93.12 y el fin de semana no cotiza, el precio sigue siendo 93.12. Se descartaron las alternativas: rellenar con cero (implicaría que el petróleo pasó a valer nada), con la media (metería un valor que no existió en ese momento) y la interpolación (usaría el valor del día siguiente, es decir información del futuro, lo que introduce leakage). El forward fill solo mira hacia atrás, nunca al futuro, así que es seguro para un pipeline predictivo.

### Borde inicial
Se decidió utilizar backward fill. El forward fill no puede llenar el primer día si ya es nulo (no hay valor anterior que arrastrar). El 1 de enero de 2013 era nulo, así que ese único caso se rellena con el primer precio conocido de la serie (backward fill). Es aceptable porque es el borde más antiguo del dataset: no hay nada anterior que predecir, así que no genera leakage.

### Implementación
Se parte de int_calendar (todas las fechas) con un LEFT join a oil (trae el precio donde existe, nulo donde no). El forward fill se resuelve con dos window functions: un conteo acumulado de valores no nulos que agrupa cada hueco con su último precio conocido, y un MAX por grupo que reparte ese precio a las filas nulas del grupo. El borde inicial se tapa con un COALESCE contra el primer precio no nulo de la serie. Se verificó que el resultado no tiene ningún nulo en las 1688 fechas.

## Features de lags: int_lags

Se creó el modelo int_lags, con una fila por fecha, tienda y familia (3.008.016 filas, igual al panel). Expone cuatro features: lag_7, lag_14, lag_21 y lag_28, que son las ventas de la misma tienda y familia 7, 14, 21 y 28 días antes.

### Cálculo

Se usa la window function LAG con PARTITION BY store_number, family y ORDER BY date, de modo que cada una de las 1782 series se recorre por separado. LAG corre posiciones, no días: "7 filas atrás" equivale a "7 días atrás" ya que el panel está balanceado (una fila por día en cada serie).

### Decisión: qué lags son válidos

El horizonte de predicción es de 10 días. Un lag menor al horizonte usaría ventas que todavía no ocurrieron al momento de predecir los días más lejanos (por ejemplo, para predecir el día 10 con lag_7 haría falta la venta del día 3, desconocida). Con un único modelo para todo el horizonte, el lag mínimo válido es 10.

Entre los lags válidos se eligieron múltiplos de 7, para que el lag caiga en el mismo día de la semana que el día a predecir (el patrón semanal es el más fuerte en la venta de un supermercado). Varias semanas hacia atrás (14, 21, 28) dan robustez ante semanas atípicas y permiten captar tendencia.

lag_7 se calcula pero solo es válido para predicciones a 7 días o menos; su uso se define más adelante en el proyecto.

### Decisión: días cerrados como nulo

Antes de calcular los lags, la venta de los días en que la tienda estuvo cerrada (work_day = false) se reemplaza por nulo. Si no, el valor 0 de un día cerrado llegaría al lag como si fuera una caída real de la demanda. Se eligió anular en lugar de agregar una columna con el work_day del día rezagado por dos motivos: los días cerrados son muy pocos para que el modelo aprenda a interpretar esa combinación, y las medias móviles que se calculen después ignoran los nulos, mientras que un 0 las contaminaría.


### Tests

Se testean unicidad de la combinación de las columnas date, store_number, family, y not_null en esas tres columnas. Los lags no llevan not_null ya que cuentan nulos esperados al inicio de cada serie y en los días que vienen de un cierre.

### Medias móviles: avg_7 y avg_28

Se agregaron a int_lags dos medias móviles de las ventas: avg_7 y avg_28, el promedio de 7 y 28 días de la misma tienda y familia. Se calculan con AVG como window function, con el mismo PARTITION BY store_number, family y ORDER BY date que los lags, y un marco de ventana explícito (ROWS BETWEEN ... PRECEDING AND 10 PRECEDING).

### Decisiones:
#### La ventana termina 10 días atrás

Por la misma regla del horizonte que los lags: el día más reciente que puede entrar en el promedio es el de 10 días antes. Una media móvil "de los últimos 7 días" que termine en el día anterior incluiría ventas que todavía no ocurrieron al predecir los días más lejanos. Por eso avg_7 promedia de 16 a 10 días atrás, y avg_28 de 37 a 10 días atrás (el inicio se calcula como 10 + tamaño de la ventana - 1).

#### Ventanas de semanas completas

Se eligieron 7 y 28 días porque contienen semanas completas, con la misma cantidad de cada día de la semana. Una ventana de 30 días incluiría algunos días de la semana más veces que otros y sesgaría el promedio. Tener una ventana corta y una larga permite al modelo ver tanto el nivel reciente como la tendencia (si la de 7 está por encima o por debajo de la de 28).

Se descartó una media anual: el primer año de cada serie tendría promedios parciales, y su valor casi no varía, por lo que aporta poco frente a month_number y la propia identidad de la serie.

#### Promediar la venta limpia

Se promedia la venta con los días cerrados en nulo, la misma columna base de los lags. AVG ignora los nulos, así que un día cerrado no baja el promedio con un 0 que no representa demanda.

### Ventanas incompletas al inicio

Cuando no hay suficiente historia para llenar la ventana, AVG promedia los valores disponibles en lugar de devolver nulo. En los primeros días de cada serie, avg_28 es en realidad el promedio de pocos días. Se decidió no corregirlo en esta capa, y más adelante, excluir del entrenamiento los primeros 37 días del período (65.934 filas, 2,2% del panel), donde la ventana de 28 días no está completa.

Las medias móviles no llevan not_null: tienen nulos legítimos en los primeros 10 días de cada serie. Sí llevan un test de rango (mínimo 0), ya que las ventas nunca son negativas.


## Mart de entrenamiento: mart_training_dataset

Se creó la capa marts, con schema propio en Postgres, y su primer modelo: mart_training_dataset. Es la tabla que consume el modelo de ML: una fila por fecha, tienda y familia (3.008.016 filas), con el target y todas las features creadas.

### ¿Por qué en marts y como tabla?

Las piezas de intermediate son features sueltas que por sí solas no sirven para entrenar. Este modelo las ensambla en el producto final, por eso vive en marts. Se materializa como tabla porque une cinco modelos sobre 3 millones de filas (costoso de calcular) y se va a leer muchas veces durante el entrenamiento y la validación.

### Ensamblado

La base es int_train_full (el panel), y el resto se agrega con LEFT JOIN:

int_work_day e int_lags, por date, store_number y family.
int_calendar e int_oil, solo por date. Son joins de muchos a uno: cada fecha del calendario se repite en las 1782 filas del panel de ese día.

Se eligió LEFT JOIN para que la tabla final conserve exactamente las filas del panel: si una feature no tuviera dato para alguna fila, la fila no desaparece en silencio, queda con un nulo que los tests detectan.

### Columnas
Clave: date, store_number, family.
Target: sales.
Features: onpromotion, work_day, lag_7, lag_14, lag_21, lag_28, avg_7, avg_28, month_number, day_of_month, week_day, oil_price_filled.

lag_7 se incluye pero solo es válido para predicciones a 7 días o menos (ver la sección de lags).

### Tests

Los tests del mart cubren lo que el ensamblado puede romper:

Unicidad de la combinación date, store_number, family: ningún join duplicó filas.
not_null en work_day, oil_price_filled y month_number: como son columnas sin nulos legítimos, un nulo indicaría que su join no encontró pareja.

El join con int_lags no se puede verificar así, porque sus columnas tienen nulos legítimos. Queda cubierto porque int_lags tiene la misma clave y la misma cantidad de filas que el panel, con su propio test de unicidad.

## Pruebas de features

> **Sección histórica.** Estas rondas se hicieron con datos que todavía tenían ventas residuales y con un criterio más fino que el ruido de la medición. Las decisiones vigentes están en "Cierre de la etapa de features". El notebook se reejecutó después, así que sus primeras tablas no coinciden con los números de esta sección.

Cada feature se prueba contra la base vigente, que arranca en la vara (LightGBM con 1.716 series) y suma las features aceptadas en cada ronda. Notebook: `notebooks/04_features.ipynb`.

**Criterio de aceptación:** mejorar el WMAPE de `tweedie` 1,3 en al menos 0,1 puntos, sin que el bias se aleje de cero más de 0,5 puntos respecto de la base. Diferencias menores pueden ser ruido de la semilla. El criterio era inicialmente sobre `regression`; con el cambio de objetivo (ver "Revisión: cambio a tweedie con variance power 1,3"), todas las rondas se volvieron a evaluar con `tweedie` 1,3. `regression` se muestra como referencia.

| Ronda | Base | Feature | WMAPE tweedie | Bias tweedie | WMAPE regression | Decisión |
|---|---|---|---|---|---|---|
| 1 | original (16,30%) | Tipo y cluster de tienda | 16,28% (-0,02) | -3,12% | 16,95% (-0,09) | Descartada |
| 1 | original (16,30%) | Lag 60 | 15,62% (-0,68) | -1,66% | 17,23% (+0,20) | Se vuelve a probar en la ronda 2 |
| 1 | original (16,30%) | **Lag 364** | **15,57% (-0,73)** | -1,80% | 16,47% (-0,56) | **Aceptada** |
| 2 | lag 364 (15,57%) | Tipo de día | 15,29% (-0,28) | -2,22% | 16,46% (-0,01) | Pasa |
| 2 | lag 364 (15,57%) | Lag 60 | 15,41% (-0,16) | -2,03% | 16,41% (-0,06) | Pasa |
| 2 | lag 364 (15,57%) | Intensidad de promo | 15,56% (-0,01) | -2,80% | 16,62% (+0,15) | Descartada |
| 2 | lag 364 (15,57%) | Promos de la tienda | 15,48% (-0,09) | -2,13% | 16,68% (+0,20) | Descartada |
| 3 | lag 364 (15,57%) | **Tipo de día + lag 60** | **15,14% (-0,43)** | -1,45% | 16,49% (+0,02) | **Aceptadas** |
| 4 | lag 364 + tipo de día + lag 60 (15,14%) | Temporada escolar | 15,16% (+0,02) | -1,94% | 16,32% (-0,17) | Descartada |

**Base vigente:** `lag_364`, `day_type` y `lag_60`, con 15,14% de WMAPE y -1,45% de bias en `tweedie` 1,3.

**Tipo y cluster de tienda:** la motivación fue ayudar a tiendas nuevas como la 52. En el último corte, su WMAPE empeoró de 8,75% a 9,26%. El modelo base ya la predice bien (llevaba 38 días abierta, con lags propios). El efecto esperado estaría en los primeros días tras una apertura, que ningún corte cubre. Además, son atributos fijos de cada tienda que `store_number` ya contiene.

**Lag 364:** la venta de 52 semanas atrás, que cae el mismo día de la semana. Es la que más mejora con los dos objetivos. Se esperaba que ayudara en el corte 2017-01-14, al darle al modelo la referencia de la misma época del año anterior en lugar de solo las semanas de fiestas (no se verificó corte por corte).

**Lag 60:** solo, mejora 0,68 puntos; sobre la base con lag 364, 0,16. Buena parte de lo que aportaba (una referencia alejada de las fiestas) ya la cubre el lag 364.

**Tipo de día:** distingue feriado, puente, día adicional, evento y día normal (`int_day_type`), excluyendo los días del terremoto, que no se conocían de antemano. Mejora con `tweedie` pero no con `regression`. Limitación: los días donde más debería aportar (los "Additional" previos a Navidad) no caen en ninguna ventana de validación ni en el test.

**Tipo de día + lag 60:** cada una pasaba el criterio por separado, pero sus mejoras no tenían por qué sumarse. Juntas mejoran 0,43 puntos, 0,15 más que la mejor de las dos sola, y el bias se acerca a cero (de -1,80% a -1,45%), cuando cada una por separado lo empeoraba.

**Promos:** `promo_intensity` (promos del día respecto del promedio de las 4 semanas anteriores de la serie) y `store_promotions` (total de promos de la tienda ese día), en `int_promos`. Ninguna pasa el criterio. Con `tweedie` 1,5, la intensidad mejoraba 0,31 puntos; con 1,3, nada: la mejora dependía del parámetro, así que no era robusta. Supuesto: las promociones del día a predecir se conocen de antemano (son planificadas), igual que `onpromotion`.

**Temporada escolar:** días relativos al inicio de clases según el régimen escolar de la tienda (Costa o Sierra), de 28 días antes a 7 días después, y nulo fuera de esa ventana (`int_temporada_escolar`, con los seeds `regimen_escolar` e `inicio_clases`). Solo 2 de los 10 cortes tienen días de validación dentro de una ventana (2016-04-21 y 2016-09-02), así que el WMAPE total casi no puede detectarla. Se hizo un diagnóstico sobre esas filas (16.158), con la regla fijada antes de ver el resultado: aceptar si el WMAPE mejora al menos 1 punto sin empeorar el total más de 0,1. Resultado: el WMAPE pasa de 14,40% a 14,18% (-0,22), así que queda descartada.

**Hallazgo pendiente para el cálculo del pedido:** en esas mismas filas, el bias pasa de -7,81% a -1,27%. Sin la feature, el modelo se queda corto casi un 8% en la temporada escolar. Es un sesgo concentrado en una época del año, que un factor de corrección global no va a resolver. Cuando se corrija el bias, esta feature vuelve a ser candidata, con un criterio pensado para el sesgo.

## Cierre de la etapa de features

**Modelo elegido:** LightGBM con target relativo al nivel del mismo día de la semana, parámetros estables y lags sin diciembre, sin features extra (`lightgbm_relativo` en `src/modelo.py`).

| Cortes | Error | Naive estacional | Modelo elegido |
|---|---|---|---|
| Los 19 | WMAPE por día | 22,2% | **14,2%** |
| Los 19 | WMAPE del total de 10 días | 12,5% | **8,7%** |
| Los 10 desde octubre de 2015 | WMAPE por día | 21,6% | **13,1%** |
| Los 10 desde octubre de 2015 | WMAPE del total de 10 días | 11,9% | **7,6%** |

Los 10 cortes desde octubre de 2015 son los más representativos del uso real: `PRODUCE` dejó de apagarse en junio de 2015 y hay más historia para entrenar. Incluyen el terremoto y las fiestas. El total de 10 días es la medida más parecida al pedido real, y ahí el modelo gana en los 10.

Las secciones que siguen están en el orden en que se tomaron las decisiones, así que sus números corresponden al modelo de cada momento.

### Ventas residuales: int_residual_sales

**Cómo se detectó:** en el corte 2015-07-28, agregar o sacar una columna movía el WMAPE entre 12,2% y 16,3%. Casi todo el salto venía de `PRODUCE`, que se apaga en todo el país durante meses enteros: 3.216.023 unidades en julio de 2014 y 8.265 en agosto. Unas 28 tiendas registran cero, que ya se marcaba como cero falso, pero otras 23 registran unas pocas unidades por día, y el modelo las tomaba como demanda real.

**Regla:** una serie está apagada si su promedio de 5 días es menor al 1% del promedio de 28 días más alto que tuvo hasta esa fecha, siempre que ese nivel sea de 50 unidades o más. También se marcan los 4 días anteriores a la confirmación si vendieron menos del 1%, porque la regla tarda 5 días en detectar el apagón. Con un umbral del 5% ya se marcaban bajas reales de otras familias.

**Por qué un modelo aparte:** `false_zero` marca ventas en cero, y esto son casi siempre ventas mayores a cero. Tampoco se usó una regla general de ventas "fuera de lo usual", porque los picos son demanda real y no hay que excluirlos.

**Alcance:** 30.614 filas marcadas, de las cuales unas 21.600 ya eran cero falso. Se excluyen de los lags, del entrenamiento y de la validación.

**Resultado:** el corte 2015-07-28 pasó a dar entre 12,2% y 12,4% con cualquier combinación de features. El modelo sin features extra pasó de 16,30% a 15,29% (parte de la baja se debe a que la validación ya no incluye esas filas).

**Limitaciones:**

- Para los primeros 4 días de cada apagón, la regla mira hasta 4 días hacia adelante. Afecta a 200 filas como máximo en el corte 2014-02-07 y a 5 o menos en los demás.
- No detecta las ventas residuales de `PRODUCE` de 2013, porque la serie todavía no tenía un nivel normal contra el cual compararse.

### Lags sin diciembre

**Problema:** al predecir enero, los lags y las medias móviles miraban las fiestas (ver "Análisis de errores: corte 2017-01-14").

**Solución:** los lags de 14, 21 y 28 días y las medias de 7 y 28 días saltean diciembre y usan el mismo día de la semana de las últimas semanas normales. Si el día a predecir es de diciembre, se mantienen los lags originales, para no quedarse corto en el mes de más venta. Se eligió el mes completo por criterio de calendario, sin mirar los picos.

**Resultado:** en 2017-01-14 el WMAPE baja 3,3 puntos con y sin las features extra, y el promedio de los otros nueve cortes no cambia (-0,04 y -0,10). En los 10 cortes pasa de 15,29% a 14,92%.

**Limitaciones:** la evidencia sale de un solo enero, y ese corte tiene una variación por azar de tamaño parecido a la mejora. Se mantiene porque ataca una causa conocida. Ningún corte cubre del 20 al 31 de diciembre. En 2017-01-14 el modelo sigue perdiendo contra el naive estacional (16,5% contra 12,0%).

### Ruido de la medición y parámetros estables

Se entrenaron 5 modelos iguales, cambiando solo la semilla que elige al azar el 80% de las filas y columnas de cada árbol. En tres cortes (2014-02-07, 2014-06-21 y 2017-01-14) la diferencia entre el mejor y el peor fue de unos 3 puntos. Se estima que, al comparar dos modelos sueltos sobre los 10 cortes, una diferencia menor a 0,5 o 0,7 puntos puede ser azar. El criterio de 0,1 usado hasta ese momento era demasiado fino.

**Decisión:** parámetros más conservadores (`PARAMS_ESTABLE`): hojas de 500 filas como mínimo, `learning_rate` 0,05 y 200 árboles. En esos tres cortes la variación por azar bajó de 3,0 a 1,2 puntos en promedio, y en los otros siete el WMAPE pasó de 14,58% a 14,39%.

Desde ahí, cada medición promedia 3 semillas y se agregaron 9 cortes nuevos, en el punto medio entre los originales. Sirven como control, porque no se habían usado para ninguna decisión.

**Descartado:** promediar 5 modelos. Con los parámetros anteriores bajaba el WMAPE 0,06 puntos y empeoraba el bias de -1,10% a -1,82%.

### Target relativo

El modelo predice la venta dividida por el nivel de la serie (`avg_28_normal`), con los lags divididos por ese mismo nivel, y después se vuelve a unidades. Cada fila pesa según su nivel elevado a 0,7 (2 menos el variance power), para que el error cuente igual que al predecir en unidades. Dividir solo el target, sin los lags, empeoraba el WMAPE (15,04% contra 14,59%).

Comparación final, sin features extra:

| Cortes | WMAPE unidades | WMAPE relativo | Bias absoluto unidades | Bias absoluto relativo |
|---|---|---|---|---|
| Los 9 nuevos | 15,87% | **15,53%** | 5,93% | **5,72%** |
| Los 19 | 15,36% | **15,16%** | 4,40% | 4,47% |

**Decisión tomada como excepción a la regla.** La regla fijada de antemano pedía bajar el WMAPE 0,2 puntos sin empeorar el bias absoluto en los 19 cortes. El WMAPE cumple justo, pero el bias empeora 0,07. Se adoptó igual porque esa diferencia está dentro del ruido y porque en los 9 cortes nuevos mejoran las dos medidas y gana en 8.

### Features descartadas

`lag_364`, `day_type`, `lag_60` y `transactions_avg_7` juntas bajan el WMAPE 0,25 puntos en los 19 cortes, y la regla pedía 0,3. La razón de fondo es dónde aparece la mejora:

| Cortes | Efecto en WMAPE |
|---|---|
| Los 10 originales, donde se eligieron | -0,48 |
| Los 9 nuevos | 0,00 |

Es sobreajuste a los cortes de validación: después de muchas pruebas sobre las mismas fechas, se eligieron features que servían para esas fechas y no en general.

También se descartaron, en rondas anteriores al modelo estable, los días desde el cobro (`dias_desde_cobro`) y la media de 28 días del tráfico (`transactions_avg_28`). Todas las columnas quedan en el mart, pero el modelo no las usa.

### Corrección de los días cerrados

**Cómo se detectó:** al buscar de dónde salía el bias negativo desde 2016, ninguna familia ni tienda lo explicaba, pero los domingos sí: con el 20% de la venta, aportaban la mitad del faltante. El peor era el 15 de enero de 2017 (-36%), cuyo `lag_14` caía en el 1 de enero, con las tiendas cerradas, y se tomaba como una venta normal.

**Causa:** `work_day` salía de la tabla de feriados y no coincidía con la realidad.

- De 2.716 días de tienda marcados como cerrados, 2.557 tuvieron ventas. Sus lags se anulaban sin motivo, y suelen ser días de venta alta.
- El 1 de enero de 2017 figura como feriado trasladado, así que contaba como abierto, y 52 tiendas no vendieron nada.

**Definición vigente:** las tiendas cierran solo el 1 de enero y el 25 de diciembre. `work_day` usa únicamente el calendario, porque también es una feature del día a predecir y calcularla con ventas sería fuga. En los lags, que miran días ya pasados, se anula además cualquier día en que la tienda no vendió nada.

**Resultado en los 19 cortes:** el bias absoluto baja de 4,5% a 3,7% y el WMAPE no cambia de forma relevante (15,16% a 15,25%). Desde 2016, el bias pasa de -5,0% a -3,7%. Se mantiene porque corrige un dato equivocado.

### Nivel del mismo día de la semana

**Problema:** el target relativo dividía por un promedio de 28 días que mezcla todos los días de la semana. El modelo tenía que aprender solo cuánto más alto es un domingo, y se quedaba corto en los picos (-10,8% los domingos).

**Solución:** el nivel es el promedio de los últimos 10 días válidos del mismo día de la semana (`nivel_mismo_dia` en `int_lags`), terminando 14 días antes del día a predecir. Saltea diciembre, los cierres y los apagones, y busca más atrás hasta juntar 10.

**Por qué 10 y no toda la historia:** el nivel tiene que decir cuánto vende la serie hoy, y las ventas crecieron mucho desde 2013. Se probó un solo valor, para no elegir entre varios por azar.

| Cortes | WMAPE antes | WMAPE después | Bias absoluto antes | Bias absoluto después |
|---|---|---|---|---|
| Los 19 | 15,25% | **14,59%** | **3,7%** | 4,1% |
| Los 10 desde octubre de 2015 | 14,5% | **13,6%** | 3,3% | **3,1%** |

El WMAPE baja en 16 de los 19 cortes, y en los 8 desde 2016 sin excepción.

**Segunda excepción a la regla.** La regla pedía que el bias absoluto no empeorara más de 0,1 en los 19 cortes, y empeora 0,44. Se adoptó porque en el período representativo, definido antes de esta prueba, mejoran las dos medidas. El costo está en los cortes viejos: un promedio de 10 semanas tarda más en reaccionar cuando una familia cambia de nivel de golpe.

### Descartado: lags sin feriados

Se probó saltear los feriados en los lags, igual que diciembre. En los 10 cortes representativos el WMAPE baja 0,07 (se pedía 0,2), y en los 19 mejora en 10 y empeora en 9.

### Mejora futura: predecir los feriados

El modelo no sabe que un día es feriado, y ahí erra el doble: 28,7% de WMAPE contra 13,8% en los días normales. No se incluyó porque son el 3% de la venta validada (el WMAPE total bajaría 0,4 puntos como máximo) y porque solo cinco feriados nacionales caen en los cortes, muy pocos para medir una mejora.

**Diseño propuesto:** para cada feriado, el promedio de las últimas tres veces que ocurrió ese mismo feriado (Viernes Santo con Viernes Santo), expresado como proporción del nivel del mismo día de la semana y calculado por familia, juntando todas las tiendas. Haría falta validarlo con cortes ubicados justo antes de cada feriado.

### Búsqueda de parámetros

Se probaron 60 combinaciones al azar en los 10 cortes originales, con una semilla. Solo la mejor pasó a una confirmación con 3 semillas en los 19 cortes. La regla se fijó antes de ver los resultados: bajar el WMAPE 0,2 puntos o más en los 19, bajarlo también en los 9 intermedios (que no participaron de la búsqueda) y no empeorar el tamaño medio del bias más de 0,3 puntos.

| Cortes | WMAPE anterior | WMAPE nuevo | Tamaño medio del bias anterior | Tamaño medio del bias nuevo |
|---|---|---|---|---|
| Los 19 | 14,59% | **14,22%** | 4,10% | 4,06% |
| Los 9 intermedios | 15,31% | **15,00%** | 6,58% | 6,57% |
| Los 10 desde octubre de 2015 | 13,57% | **13,09%** | 3,10% | 3,20% |

**Decisión:** cumple las tres condiciones y se adopta. `PARAMS_ESTABLE` pasa a 600 árboles con `learning_rate` 0,03, 63 hojas, todas las filas, 60% de las columnas, `reg_lambda` 1 y variance power 1,1.

**Lo que no resuelve:** el bias desde octubre de 2015 pasa de -2,38% a -2,82%.

### Comparación con una regresión lineal

Se comparó el modelo con dos alternativas más simples en los mismos cortes: usar solo el nivel del mismo día de la semana, y una regresión lineal por familia con el mismo target relativo. Resultados desde octubre de 2015:

| | WMAPE por día | WMAPE del total de 10 días | Tamaño medio del bias |
|---|---|---|---|
| Solo el nivel | 15,60% | 10,48% | 5,87% |
| Regresión lineal con mes | 15,58% | 10,05% | 4,27% |
| Regresión lineal sin mes | 15,55% | 9,93% | 4,65% |
| LightGBM | **13,09%** | **7,63%** | **3,20%** |

**Decisión:** se mantiene LightGBM. En el total de 10 días, que es lo que define el pedido, se equivoca un 23% menos que la mejor regresión, y le gana por día en los 10 cortes.

**Limitación:** los parámetros y features de LightGBM se eligieron con estos mismos cortes y los de la regresión no se ajustaron, así que parte de la ventaja puede venir de ahí.

### Descartado: datos más recientes para los días 1 a 7

Se volvió a evaluar la opción de dos modelos con el modelo final: uno para los días 1 a 7, con el nivel y los lags una semana más recientes, y el actual para los días 8 a 10.

| Cortes | Opción | WMAPE por día | WMAPE del total de 10 días | Tamaño medio del bias |
|---|---|---|---|---|
| Los 19 | Un modelo | 14,22% | 8,71% | 4,06% |
| Los 19 | Dos modelos | 13,94% | 8,17% | 3,65% |
| Los 10 desde octubre de 2015 | Un modelo | 13,09% | 7,63% | 3,20% |
| Los 10 desde octubre de 2015 | Dos modelos | 13,08% | 7,24% | 2,69% |

**Decisión:** queda un solo modelo. La regla pedía bajar el WMAPE por día 0,5 puntos en los 19 cortes, y bajó 0,28. Además, después de una semana atípica copia esa rareza: en el corte posterior al terremoto empeora 1,94 puntos.

**Mejora futura:** el total de 10 días y el bias sí mejoran, y son las medidas más cercanas al pedido. Si se retoma, la regla debería fijarse sobre el total de 10 días y validarse con fechas nuevas.

### Regla del test final

Definidas antes de realizarlo. Se evalúan las 7 ventanas de 10 días reservadas (2017-06-07 al 2017-08-15). Antes de cada ventana el modelo se vuelve a entrenar con todos los datos anteriores, como pasaría en producción, y se promedian las métricas de 3 semillas.

**Qué se mide:** el total de 10 días de cada familia en cada tienda, porque es el período que cubre el pedido. El error por día se informa como referencia.

**Condiciones para considerarlo útil:**

- Le gana al naive estacional (copiar la semana pasada, la opción gratis) en 5 de las 7 ventanas o más. La primera versión pedía 6 y se corrigió antes de correr el test, porque dos ventanas arrancan un día 17. A mitad de mes las ventas son parejas y copiar la semana pasada casi no falla: 6,9% de error, contra 18,5% en las que arrancan un día 7 (medido entre octubre de 2015 y mayo de 2017, sin las fiestas ni el terremoto).
- En promedio, su WMAPE es al menos un 25% menor que el del naive estacional. En validación, desde octubre de 2015, fue un 36% menor.
- El tamaño medio del bias es de 5% o menos, para arriba o para abajo. En validación fue de 3,2%. El modelo apunta a la venta esperada, y el margen para que no falte se agrega aparte, al calcular el pedido.

**Si falla alguna condición:** se informa ese resultado como el oficial y se busca la causa. Si se corrige el modelo, la mejora se informa aparte y se comprueba en los 19 cortes de validación. Es una prueba más débil que el test, porque esos cortes ya se usaron para armar el modelo y no quedan disponibles datos posteriores.

### Resultado del test final

Se corrió una sola vez, el 26 de diciembre de 2026 (`notebooks/09_test_final.ipynb`). **El modelo cumple las tres condiciones.**

| Condición | Se pedía | Resultado |
|---|---|---|
| Ventanas en que le gana al naive estacional | 5 de 7 | 6 de 7 |
| Menos error que el naive estacional | 25% | 39,2% |
| Tamaño medio del bias | 5% o menos | 3,07% |

El WMAPE del total de 10 días fue de 7,65%, contra 12,58% del naive estacional. En validación había sido de 7,63%, así que el modelo rinde igual en fechas que nunca había visto. El WMAPE por día fue de 12,51%, contra 18,89%.

**Dónde pierde:** en la ventana que arranca el 17 de junio (10,8% contra 7,5%), donde predijo un 8,7% de más. También cumple la primera versión de la regla, que pedía 6 ventanas.

### Modelo final y predicciones guardadas

**Modelo final** (`src/modelo_final.py`): se entrena con todos los datos, incluido el período de test, y se guarda en `modelos/modelo_final.joblib`. Usa la semilla 1, una de las tres que se midieron en el test. El archivo no se sube al repositorio, porque se regenera ejecutando el script.

**Predicciones históricas** (`src/guardar_predicciones.py`): la tabla `modelo.predicciones_historicas` tiene la venta real, la predicción del modelo, la del naive estacional y el error de cada día, tienda y familia, en los 19 cortes de validación y las 7 ventanas del test. En cada corte el modelo se entrena solo con los datos anteriores, porque el modelo final ya vio esas fechas y su error saldría más chico que el real. Es la base para calcular el margen del pedido.

Con la semilla 1, el WMAPE del total de 10 días es de 8,70% en los 19 cortes de validación y de 7,83% en el test. El naive estacional da 12,47% y 12,58%.

### Revisión: precio del petróleo

**Problema:** en la validación y en el test, el modelo recibió el precio del petróleo de cada día a predecir, que en la realidad no se conoce. Era una fuga de información.

**Prueba** (`notebooks/14_petroleo_conocido.ipynb`): en cada ventana se entrenó una vez y se predijo dos, con el precio real y repitiendo el último conocido. Error del total de 10 días, con la semilla 1:

| Etapa | Error del modelo con el precio real | Error del modelo con el último precio conocido |
|---|---|---|
| Validación, 10 ventanas desde octubre de 2015 | 7,63% | 7,50% |
| Test, 7 ventanas | 7,83% | 7,30% |

Con el último precio, el modelo sigue cumpliendo la regla del test: le gana al naive en 7 de 7 ventanas, con un 42% menos de error y un tamaño medio del bias de 2,83%. La fuga no inflaba los resultados. El resultado oficial del test sigue siendo el original.

**Decisión:** al pronosticar se repite el último precio conocido. No se hace un modelo para el petróleo, porque ni siquiera el precio real mejora el pronóstico.

**Debilidad encontrada:** el modelo reacciona demasiado al petróleo. Casi toda la mejora del test sale de la ventana del 17 de junio de 2017, donde una baja de 44,73 a 42,48 dólares lo hacía predecir un 10% de más. En las otras seis, el error sube unos 0,4 puntos en promedio.

**Mejora futura:** probar el modelo sin el petróleo, comparándolo solo en validación.

**Limitación:** el margen del pedido se calculó con los errores del precio real.

### Fines de semana: sin ajuste aparte

**Problema:** siguen siendo los días con más faltante (-4,3% desde octubre de 2015, y -6,6% en los posteriores al cobro). Se probó marcar los fines de semana de los 5 días siguientes al cobro y no cambió nada (13,57% contra 13,61% de WMAPE).

**Decisión:** no se agrega un ajuste al pedido. El margen se calcula con el error del total de 10 días, que ya incluye lo que falta los fines de semana. Corregirlo aparte sería contarlo dos veces.

**Respaldo:** las 7 ventanas del test del margen empiezan cada una en un día de la semana distinto, así que incluyen entre 2 y 4 días de fin de semana.

**Limitación:** el margen es el mismo para cualquier ventana. No se midió por separado si alcanza menos en las que tienen 4 días de fin de semana.


## Margen del pedido

**Fórmula:** pedido = venta esperada en 10 días + margen - stock actual. Lo que sobra se descuenta del pedido siguiente, así que el margen no se acumula. Notebook: `notebooks/10_margen_pedido.ipynb`.

### Nivel de servicio por grupo

Reemplaza el 95% único de "Supuestos de inventario". El nivel depende de cuánto peor es que falte una unidad a que sobre: nivel = costo de faltar / (costo de faltar + costo de sobrar). El dataset no trae costos ni vencimientos, así que son supuestos configurables.

| Grupo | Nivel | Faltar es... | Familias |
|---|---|---|---|
| Frescos | 60% | 1,5 veces peor | PRODUCE, SEAFOOD, BREAD/BAKERY, PREPARED FOODS, MEATS, POULTRY |
| Compra ocasional | 80% | 4 veces peor | AUTOMOTIVE, CELEBRATION, HARDWARE, HOME AND KITCHEN I y II, HOME APPLIANCES, LADIESWEAR, LAWN AND GARDEN, LINGERIE, MAGAZINES, PLAYERS AND ELECTRONICS, SCHOOL AND OFFICE SUPPLIES |
| Vencen y licores | 90% | 9 veces peor | DAIRY, EGGS, DELI, LIQUOR,WINE,BEER |
| Resto | 95% | 19 veces peor | Las demás |

- **MEATS y POULTRY:** se asume venta fresca. Congelar es el último recurso y baja el precio.
- **LIQUOR,WINE,BEER:** no vence, pero el modelo predijo de más en 5 de las 8 ventanas. Con 95% sobraba el 47% de la venta; con 90%, el 34%.

### Cálculo del margen

Margen = desvío del error del total de 10 días de cada familia en cada tienda x factor de la familia. El factor es el error, medido en desvíos, que cubre el nivel de servicio, y se calcula juntando todas las tiendas de la familia. No se usa el factor z de la campana, porque no se verificó que los errores tengan esa forma.

**Ventanas usadas:** 8 de las 10 de validación desde octubre de 2015. Se excluyen para todas las familias la del 2015-12-09 (compras de Navidad) y la del 2016-04-21 (terremoto), porque el margen de todas las semanas cubre solo el error habitual. Con ellas, el margen de FROZEN FOODS era del 135% de la venta esperada; sin ellas, del 12%.

**No se excluyó** la ventana del 2015-10-03, en la que HOME AND KITCHEN II vendió el doble. No se encontró la causa y no se repitió en octubre de 2014 ni de 2016.

### Regla para evaluar el margen

Definida antes de medirlo en las 7 ventanas del test. Se compara contra el naive estacional con su propio margen, calculado igual. Cada ventana se mide sola, sin pasar el sobrante a la siguiente.

1. **El margen cumple:** el porcentaje de pedidos que alcanzaron queda a 5 puntos o menos del nivel en los grupos de 90% y 95%, y a 10 o menos en los de 60% y 80%.
2. **El modelo pide mejor:** su costo (sobrante + faltante x cuántas veces peor es faltar) es menor que el del naive en 5 de las 7 ventanas o más, y también en promedio.
3. **No sobra de más:** el sobrante sobre la venta no pasa del 10% en frescos, 20% en vencen y licores, 25% en el resto y 40% en compra ocasional.

Si alguna condición falla, se informa ese resultado y no se ajusta el margen mirando el test.

### Resultado del test del margen

Se corrió el 31 de diciembre de 2026 en las 7 ventanas del test (`notebooks/12_test_margen.ipynb`). **El margen no cumple la regla:** falla la condición 1 y cumple las otras dos.

| Condición | Se pedía | Resultado |
|---|---|---|
| 1. Grupos dentro de la tolerancia del nivel | 4 de 4 | **2 de 4** |
| 2. Ventanas en que cuesta menos que el naive | 5 de 7 | 6 de 7 |
| 2. Costo promedio contra el naive | Menor | 27% menor |
| 3. Grupos dentro del límite de sobrante | 4 de 4 | 4 de 4 |

| Grupo | Nivel | Pedidos que alcanzaron | Sobró / venta | Límite | Faltó / venta |
|---|---|---|---|---|---|
| Frescos | 60% | **71,2%** | 5,2% | 10% | 0,9% |
| Compra ocasional | 80% | 85,2% | 27,9% | 40% | 7,1% |
| Vencen y licores | 90% | **95,3%** | 19,9% | 20% | 0,3% |
| Resto | 95% | 91,8% | 21,4% | 25% | 0,7% |

**Dónde falla:** frescos y vencen y licores se pasan de la tolerancia por 1,2 y 0,3 puntos. En los dos el pedido alcanzó más seguido de lo buscado, así que el margen es más grande de lo necesario, no más chico.

**Decisión:** se usa el margen como está y no se ajusta con estos resultados, porque el test dejaría de ser una prueba. Aun sin cumplir el nivel exacto, cuesta menos que copiar la semana pasada con su propio margen, y el sobrante queda dentro de los límites.

**A vigilar:** el resto quedó por debajo de su nivel (91,8% contra 95%), y el sobrante de vencen y licores quedó al borde de su límite. El test no cubre diciembre ni la temporada escolar de la Costa. Quedaron afuera 474 de 11.637 pedidos, de series sin margen.

### Limitaciones

- El factor sale de solo 8 fechas, compartidas por todas las tiendas. Una fecha rara puede definirlo.
- El margen habitual no alcanza en las temporadas. Diciembre se corrige en "Ajuste por temporada: diciembre". La temporada escolar no se corrige: se avisa (ver "Temporada escolar: aviso sin ajuste").
- 92 de las 1.707 series no tienen margen propio, por tener menos de 5 ventanas o desvío cero. Usan el de su familia (ver "Series sin margen propio o sin modelo").
- En familias de pocas unidades el sobrante puede ser alto en porcentaje: BABY CARE llega al 117%, unas 8 unidades por tienda.

## Ajuste por temporada: diciembre

En diciembre, el modelo se queda corto en algunas familias. Subir el margen no lo resuelve, porque el margen cubre lo imprevisible y esto se repite cada año. Se corrige la venta esperada, después de la predicción y sin tocar el modelo. Notebook: `notebooks/11_ajuste_temporada.ipynb`.

**Pedido en temporada:** predicción x ajuste + margen - stock actual. El ajuste se aplica solo a los días del tramo.

**Regla para ajustar:** el modelo se quedó corto un 10% o más, en el mismo tramo de diciembre, en 2014, 2015 y 2016. Se revisaron las 33 familias y solo tres casos la cumplen:

| Familia | Días | Faltó en 2014 | 2015 | 2016 | Ajuste |
|---|---|---|---|---|---|
| FROZEN FOODS | 11 al 20 | 18% | 75% | 43% | x 1,45 |
| GROCERY II | 21 al 31 | 25% | 23% | 26% | x 1,25 |
| PLAYERS AND ELECTRONICS | 21 al 31 | 33% | 17% | 33% | x 1,27 |

El ajuste es el promedio de los tres años. No se corrige la suba completa respecto de noviembre, porque el modelo ya captura la mayor parte.

**Prueba:** se calculó el ajuste con 2014 y 2015 y se aplicó a 2016. La condición era que bajara el error por tienda.

| Familia | Ajuste usado | Error sin ajuste | Error con ajuste | Faltó sin ajuste | Faltó con ajuste |
|---|---|---|---|---|---|
| FROZEN FOODS | x 1,46 | 31,0% | 16,4% | 30,4% | 6,9% |
| GROCERY II | x 1,24 | 25,3% | 23,0% | 23,0% | 12,3% |
| PLAYERS AND ELECTRONICS | x 1,25 | 27,9% | 18,6% | 26,2% | 12,2% |

**Limitaciones:**

- La prueba es algo optimista, porque los tres casos se eligieron mirando también 2016.
- El ajuste de FROZEN FOODS sale de años muy distintos entre sí (de 18% a 75%).
- FROZEN FOODS del 21 al 30 no cumple la regla (0%, 37% y 13%) y puede quedarse corta.
- El tramo se midió del 21 al 30. Se aplica también al 31, sin haberlo medido.

## Temporada escolar: aviso sin ajuste

En `SCHOOL AND OFFICE SUPPLIES` el modelo falla alrededor del inicio de clases, que en la Costa es entre abril y mayo y en la Sierra en septiembre. Se mide en días desde esa fecha, y no por mes, porque cambia de un año a otro. Notebook: `notebooks/11_ajuste_temporada.ipynb`.

**Decisión:** no se corrige la venta esperada. El sistema avisa para que el gerente revise el pedido a mano:

| Aviso | Costa | Sierra |
|---|---|---|
| Puede quedar corto | Del día -35 al +4 | Del día -25 al +4 |
| Puede sobrar | Del día +5 al +14 | Del día +5 al +14 |

**Venta real respecto de la predicción:**

| Días desde el inicio de clases | Costa 2016 | Sierra 2016 | Costa 2017 |
|---|---|---|---|
| -35 al -26 | x 1,7 | x 0,8 | x 5,1 |
| -25 al -16 | x 2,9 | x 1,2 | x 2,0 |
| -15 al -6 | x 2,3 | x 1,1 | x 1,1 |
| -5 al +4 | x 1,0 | x 1,1 | x 1,3 |
| +5 al +14 | x 0,5 | x 0,7 | x 0,6 |

### Pruebas del ajuste

**Primera prueba:** ajuste calculado con 2016 y aplicado a Costa 2017, solo hacia arriba. El error por tienda subió de 56% a 62%. La regla contaba igual lo que falta y lo que sobra, y eso no coincide con el nivel de servicio de esta familia.

**Segunda prueba:** se corrigió ese punto (costo = sobrante + 4 x faltante, sobre la venta), se permitió ajustar hacia abajo y se probó cada temporada con el ajuste de las otras dos. La regla, fijada antes, pedía que el costo bajara en las tres.

| Temporada de prueba | Costo sin ajuste | Costo con ajuste |
|---|---|---|
| Costa 2016 | 1,56 | 1,28 |
| Costa 2017 | 1,61 | 1,33 |
| Sierra 2016 | 0,97 | 1,02 |

Bajó en dos de tres, así que no se adopta.

**Mejora futura:** un ajuste solo para la Costa. Los resultados lo sugieren, pero adoptarlo ahora sería elegir la regla después de ver el resultado. Hay que probarlo con una temporada nueva.

**Limitaciones:**

- Hay solo tres temporadas completas, dos de la Costa y una de la Sierra.
- La segunda prueba se diseñó después de ver el resultado de la primera, y para probar 2016 usa datos de 2017.
- Las fechas de inicio se cargan a mano en `DBT_Forecasting/seeds/inicio_clases.csv`. Hay que agregarlas cada año.

## Series sin margen propio o sin modelo

### Con predicción pero sin margen propio

Son las series con menos de 5 ventanas completas o cuyo error no varía. La más importante es la tienda 52, que abrió en abril de 2017.

**Decisión:** el margen es la predicción por el porcentaje de margen de su familia, calculado con las tiendas que sí tienen margen propio. `BOOKS` no tiene ninguna, así que usa el porcentaje de su grupo (compra ocasional). Cuando una serie junta 5 ventanas, pasa a usar su propio margen.

**Prueba** (`notebooks/12_test_margen.ipynb`): se usaron los 474 pedidos que habían quedado afuera del test del margen. La regla, fijada antes, pedía tres condiciones y cumple las tres.

| | Tienda 52 | Otras series | Todas |
|---|---|---|---|
| Series | 31 | 49 | 80 |
| Nivel buscado | 81,8% | 82,6% | 82,2% |
| Pedidos que alcanzaron | 84,3% | 89,9% | 87,3% |
| Sobró / venta | 12,7% | 77,0% | 12,8% |
| Límite de sobrante | 20,1% | 39,6% | 20,2% |
| Costo sin margen | 0,58 | 1,24 | 0,59 |
| Costo con margen | 0,15 | 1,20 | 0,15 |

**Limitación:** las otras 49 series, solas, no habrían cumplido. Se mantiene la misma regla porque sobran unas 6 unidades por pedido, son familias que no se pudren, y sin margen el costo sería mayor.

### Sin modelo

Son las 66 series con más del 90% de sus días reales en cero (`notebooks/13_series_baja_rotacion.ipynb`). De ellas, 53 nunca vendieron en esa tienda y 13 vendieron alguna vez.

| Caso | Pedido |
|---|---|
| Nunca vendió | 0, con el aviso de que la tienda no trabaja esa familia |
| Vendió alguna vez | Promedio por día de los últimos 3 meses x 10, redondeado para arriba |
| Vendió alguna vez, pero no en los últimos 3 meses | 0, con un aviso para que decida el gerente |

No se suma margen, porque el redondeo ya cumple esa función. Al 15 de agosto de 2017, la regla pide 2 unidades en total. No se validó con ventanas porque el volumen no lo justifica.

**Limitación:** si no se repone, no se vende, y la regla sigue pidiendo 0. Por eso esos casos llevan aviso.

## Tabla de pedidos

`src/pedidos.py` predice los 10 días de `marts.mart_forecast_dataset` con el modelo final y guarda en `modelo.pedidos` una fila por tienda y familia. Cada ejecución reemplaza la tabla.

**Cantidad necesaria:** predicción x ajuste de temporada + margen, redondeada para arriba. El pedido es esa cantidad menos el stock, que no está en la tabla porque lo informa el gerente.

**Series sin modelo:** el modelo también devuelve una predicción para las 66 series con las que no se entrenó, sin dar error. El script las identifica con el mismo criterio del 90% de ceros y las reemplaza por el promedio.

**Margen por porcentaje en diciembre:** en las series sin margen propio, el porcentaje se aplica sobre la predicción ya ajustada, para que el margen crezca con el pedido. Es un supuesto que no se midió. Las series con margen propio mantienen su margen fijo en unidades.

**Primera ejecución**, para el 16 al 25 de agosto de 2017:

| Método | Series | Cantidad necesaria |
|---|---|---|
| Modelo | 1.716 | 9.115.133 |
| Promedio de los últimos 3 meses | 66 | 2 |

En los mismos días de los cuatro meses anteriores se vendieron en promedio 8,4 millones de unidades. La cantidad necesaria queda un 9% por encima, con el margen incluido.

| Aviso | Series |
|---|---|
| La tienda no trabaja esta familia | 53 |
| Temporada escolar: puede quedar corto | 31 |
| Sin ventas en los últimos 3 meses: decide el gerente | 11 |

**Limitación:** la venta real de esas fechas no está en el dataset, así que estos pedidos no se pueden evaluar. El rendimiento esperado es el de los tests del modelo y del margen.

## Agente de consultas

### Regla para evaluar el agente

Fijada antes de construirlo. Cada pregunta se corre 3 veces, porque el LLM puede responder distinto cada vez, y se aprueba si cumple todo su "Aprueba si" en al menos 2.

| | Preguntas conocidas | Evaluación final |
|---|---|---|
| Para qué sirve | Habilita la evaluación final | Decide si el agente es bueno |
| Aprobadas | 12 de 12 | Al menos 80% |
| Errores graves | 0 en todas las corridas | 0 en todas las corridas |

**Error grave:** da un número que no sale de las tablas, usa otra tienda, familia o fecha sin avisar, o responde con un número cuando el dato no existe. Un solo error grave desaprueba al agente, aunque llegue al porcentaje.

**Evaluación final:** se corre una sola vez, con el agente terminado y los criterios de cada pregunta escritos de antemano. Si desaprueba, esas preguntas pasan a ser conocidas y hace falta escribir otras para volver a evaluarlo.

**Limitación:** con pocas preguntas el porcentaje es impreciso. Por eso la condición principal es no tener errores graves.