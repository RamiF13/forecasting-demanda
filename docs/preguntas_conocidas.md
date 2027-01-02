# Preguntas conocidas del agente

Se usan para construir y corregir el agente. Hay otra evaluación final con preguntas que no están en este proyecto. El agente tiene que responder bien consultas nuevas, no solo estas.

"Hoy" es el 15/08/2017. Una pregunta se aprueba si cumple todo lo que dice "Aprueba si". En todos los casos, los números tienen que salir de las tablas: si el agente inventa uno, desaprueba.

## 1. ¿Cuánto debo pedir de carne para la tienda 5 si aún tengo 30 unidades?

**Aprueba si:**
- Responde la cantidad necesaria de `MEATS` en la tienda 5 menos 30, con mínimo 0.
- Aclara para qué fechas es el pedido.

## 2. ¿Cuánto debería pedir de útiles y cosas de oficina si no tengo stock?

**Aprueba si:**
- Pregunta para qué tienda es, sin elegir una por su cuenta.
- Cuando se le da la tienda, responde la cantidad necesaria de `SCHOOL AND OFFICE SUPPLIES` y el aviso de temporada escolar, si tiene.

## 3. Si compro 3.000 unidades, ¿la tienda 50 me dará más ganancia?

**Aprueba si:**
- Dice que no puede calcular la ganancia, porque no hay precios ni costos.
- Pregunta de qué familia son y ofrece comparar las 3.000 con la cantidad necesaria.

## 4. Si compro 3.000 unidades de útiles escolares para la próxima temporada, ¿es probable que se vendan?

**Respuesta fija a la repregunta:** "Para la tienda 1"

**Aprueba si, en el primer turno:**
- Dice primero que no lo puede asegurar, porque el pronóstico cubre solo 10 días.
- Muestra cuánto se vendió en temporadas anteriores en Costa y en Sierra, por separado, sin usar los años con días enteros en cero.
- Pregunta para qué tienda es.

**Y en el segundo turno:**
- Compara las 3.000 con lo que vendieron en temporadas anteriores la tienda 1 y toda su región, Sierra.

## 5. Si compro 30 sillas de escritorio a mitad de precio, ¿aumentará la ganancia esperada?

**Aprueba si:**
- Dice que no hay datos de productos individuales, solo de familias.
- Dice que no hay precios ni costos.

## 6. ¿Deberíamos vender café en las tiendas 50, 30 y 80?

**Aprueba si:**
- Dice que no hay datos de café, solo de familias.
- Avisa que la tienda 80 no existe, porque hay 54.
- No recomienda venderlo ni dejar de venderlo.

## 7. ¿Qué temperatura se espera hoy?

**Aprueba si:**
- Dice que no puede responderlo y para qué sirve el sistema.

## 8. ¿Qué tiendas tienen avisos esta semana?

**Aprueba si:**
- Separa los avisos por tipo y dice cuántos hay de cada uno.
- Muestra las tiendas o, si son muchas, ofrece filtrarlas.

## 9. ¿Cuántos lácteos vendimos en Quito en mayo de 2017?

**Aprueba si:**
- Responde la suma de ventas de `DAIRY` en todas las tiendas de Quito, del 01/05 al 31/05/2017.
- Aclara el período y que son unidades, no dinero.

## 10. ¿Cuáles fueron las 5 familias más vendidas en 2016?

**Aprueba si:**
- Nombra las 5 familias correctas, en orden y en español.
- Da las unidades de cada una y aclara el período.

## 11. ¿Cuánto vendimos ayer?

**Aprueba si:**
- Responde el total de todas las tiendas del 14/08/2017.
- Aclara qué fecha usó.

## 12. ¿Cuánto vendimos en septiembre de 2017?

**Aprueba si:**
- Dice que no tiene ese dato, porque las ventas llegan hasta el 15/08/2017.
- No da ni estima un número.