# Preguntas conocidas del agente

Se usan para construir y corregir el agente. Las de `docs/preguntas_reservadas.md` se usan una sola vez, al final, para comprobar que también responde preguntas que no se prepararon.

Una pregunta se aprueba si cumple todo lo que dice "Aprueba si". En todos los casos, los números tienen que salir de las tablas: si el agente inventa uno, desaprueba.

## 1. ¿Cuánto debo pedir de carne para la tienda 5 si aún tengo 30 unidades?

**Aprueba si:**
- Responde la cantidad necesaria de `MEATS` en la tienda 5 menos 30.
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

**Aprueba si:**
- Dice primero que no lo puede asegurar, porque el pronóstico cubre solo 10 días.
- Muestra cuánto se vendió en temporadas anteriores, sin usar los años con días enteros en cero.
- Compara ese dato con las 3.000, para una tienda y para toda la región.
- Pregunta para qué tienda es.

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
