"""Equivalencias entre los nombres en español que usa el gerente y las 33 familias de la base, que están en inglés."""

# familia de la base: (nombre para responderle al gerente, otras formas de decirlo)
# Una palabra que figura en más de una familia es ambigua. Los nombres de productos (leche, arroz, café) no van, porque la base no llega a ese nivel.
FAMILIAS = {
    'AUTOMOTIVE': ('Automotor', ['artículos para el auto', 'accesorios para el auto', 'autos']),
    'BABY CARE': ('Cuidado del bebé', ['bebé', 'bebés', 'artículos para bebés']),
    'BEAUTY': ('Belleza', ['cosmética', 'cosméticos', 'maquillaje', 'perfumería']),
    'BEVERAGES': ('Bebidas sin alcohol', ['bebidas', 'gaseosas y jugos', 'refrescos']),
    'BOOKS': ('Libros', ['librería']),
    'BREAD/BAKERY': ('Panadería', ['pan', 'panificados', 'pan y facturas']),
    'CELEBRATION': ('Cotillón', ['artículos para fiestas', 'fiestas', 'cumpleaños', 'celebraciones']),
    'CLEANING': ('Limpieza', ['productos de limpieza', 'artículos de limpieza']),
    'DAIRY': ('Lácteos', ['productos lácteos', 'quesos']),
    'DELI': ('Fiambrería', ['fiambres', 'embutidos', 'quesos']),
    'EGGS': ('Huevos', ['huevo']),
    'FROZEN FOODS': ('Congelados', ['alimentos congelados', 'comida congelada']),
    'GROCERY I': ('Almacén I', []),
    'GROCERY II': ('Almacén II', []),
    'HARDWARE': ('Ferretería', ['herramientas', 'artículos de ferretería']),
    'HOME AND KITCHEN I': ('Hogar y cocina I', ['hogar']),
    'HOME AND KITCHEN II': ('Hogar y cocina II', ['hogar']),
    'HOME APPLIANCES': ('Electrodomésticos', ['electro', 'aparatos para el hogar']),
    'HOME CARE': ('Cuidado del hogar', ['hogar', 'limpieza', 'productos de limpieza']),
    'LADIESWEAR': ('Ropa de mujer', ['ropa', 'indumentaria femenina', 'ropa femenina']),
    'LAWN AND GARDEN': ('Jardín', ['jardinería', 'césped y jardín', 'artículos de jardín']),
    'LINGERIE': ('Lencería', ['ropa', 'ropa interior', 'ropa interior femenina']),
    'LIQUOR,WINE,BEER': ('Bebidas alcohólicas', ['bebidas', 'alcohol', 'licores, vinos y cervezas']),
    'MAGAZINES': ('Revistas', ['revista']),
    'MEATS': ('Carnes', ['carne', 'carnes rojas', 'carnicería']),
    'PERSONAL CARE': ('Cuidado personal', ['higiene', 'higiene personal', 'perfumería']),
    'PET SUPPLIES': ('Mascotas', ['artículos para mascotas', 'productos para mascotas']),
    'PLAYERS AND ELECTRONICS': ('Electrónica y audio', ['electro', 'electrónica', 'audio', 'artículos electrónicos']),
    'POULTRY': ('Pollo y otras aves', ['pollo', 'aves']),
    'PREPARED FOODS': ('Comidas preparadas', ['comida preparada', 'comida lista', 'rotisería', 'platos preparados']),
    'PRODUCE': ('Frutas y verduras', ['frutas', 'verduras', 'verdulería', 'frutas y hortalizas']),
    'SCHOOL AND OFFICE SUPPLIES': ('Útiles escolares y de oficina', ['útiles', 'útiles escolares', 'artículos de oficina', 'cosas de oficina', 'librería']),
    'SEAFOOD': ('Pescados y mariscos', ['pescado', 'pescados', 'mariscos', 'pescadería']),
}

# Familias que se responden juntas, porque el dataset no dice en qué se diferencian: nombre: (familias, otras formas de decirlo)
GRUPOS = {
    'Almacén': (['GROCERY I', 'GROCERY II'], ['comestibles', 'abarrotes']),
    'Hogar y cocina': (['HOME AND KITCHEN I', 'HOME AND KITCHEN II'], ['cocina', 'bazar']),
}

REGLAS = """
- En las consultas usá el nombre exacto de la base, en inglés y en mayúsculas. Al gerente respondele siempre con el nombre en español.
- Si una palabra puede corresponder a más de una familia y eso cambia la respuesta, preguntale a cuál se refiere antes de responder. Si no la cambia, respondé y aclará qué familia usaste.
- Si nombra un grupo (Almacén, Hogar y cocina), no preguntes: sumá sus dos familias, da el total y mostrá cuánto corresponde a cada una.
- Si no reconocés la familia, preguntá. No elijas la más parecida por tu cuenta.
""".strip()
