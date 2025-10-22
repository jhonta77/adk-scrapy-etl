# db_tools – Guía de uso y referencia

Este documento resume la funcionalidad disponible en `db_tools.py`, describe la configuración necesaria y muestra ejemplos de ejecución para que puedas interactuar con la base de datos desde los agentes o notebooks del curso.

## Requisitos previos

- **Python** ≥ 3.9 con las dependencias del proyecto instaladas (`pandas`, `SQLAlchemy`, `pymysql`, `python-dotenv`).
- Archivo `.env` ubicado en la carpeta `my_agent/` (mismo nivel que `tools/`) con las credenciales de MySQL.
- Acceso a una instancia MySQL con la estructura de tablas esperada (`comentarios_clasificados`, `resenas_etl`, etc.).

### Variables de entorno obligatorias

| Variable           | Obligatoria | Descripción                                    |
|--------------------|-------------|------------------------------------------------|
| `MYSQL_HOST`       | No (por defecto `localhost`) | Host o IP del servidor MySQL. |
| `MYSQL_PORT`       | No (por defecto `3306`)      | Puerto del servidor MySQL.     |
| `MYSQL_USER`       | Sí          | Usuario con permisos de lectura/escritura.     |
| `MYSQL_PASSWORD`   | Sí          | Contraseña del usuario.                        |
| `MYSQL_DATABASE`   | Sí          | Base de datos que contiene las tablas.         |

Ejemplo de `.env`:

```env
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=mi_usuario
MYSQL_PASSWORD=mi_contraseña
MYSQL_DATABASE=booking_reviews
```

> El módulo carga automáticamente este archivo mediante `load_dotenv` cuando se importa `db_tools`.

## Panorama general de funciones

| Función | Entrada destacada | Salida | Uso principal | Llama internamente a |
|---------|-------------------|--------|---------------|-----------------------|
| `_get_sql_engine()` | Ninguna | `sqlalchemy.Engine` | Construir la conexión MySQL reutilizable. | — |
| `probar_conexion_mysql()` | Ninguna | Dict con estado y versión | Diagnóstico rápido de la conexión. | `_get_sql_engine()` |
| `listar_tablas_mysql(schema=None)` | `schema` opcional | Dict con tablas y recuento | Descubrir tablas disponibles en la BD. | `_get_sql_engine()` |
| `cargar_resenas_mysql(input_file=None, table_name="comentarios_clasificados", if_exists="replace")` | Archivo origen opcional, nombre de tabla, política `if_exists` | Dict con tabla destino y filas cargadas | Enviar reseñas clasificadas de un CSV/XLSX a MySQL. | `_get_sql_engine()` |
| `consultar_resenas(...)` | Filtros (clasificación, país, score, texto, etc.) | Dict con filas encontradas y la consulta generada | Recuperar reseñas filtradas en forma de lista de diccionarios. | `_get_sql_engine()` |
| `interpretar_consulta(mensaje, table_name="comentarios_clasificados")` | Mensaje en lenguaje natural | Dict con resultados y parámetros inferidos | Traducir instrucciones libres a filtros estructurados. | `consultar_resenas()` |
| `etl_resenas(source_table="comentarios_clasificados", dest_table="resenas_etl", export_file=None)` | Tablas origen/destino, exportación opcional | Dict con métricas del ETL y ruta de archivo si se exporta | Generar un resumen agregado por bandas de score y clases. | `_get_sql_engine()` |

### Diagrama de dependencias

```
interpretar_consulta()
    └── consultar_resenas()
          └── _get_sql_engine()

etl_resenas()
    └── _get_sql_engine()

cargar_resenas_mysql()
    └── _get_sql_engine()

listar_tablas_mysql()
    └── _get_sql_engine()

probar_conexion_mysql()
    └── _get_sql_engine()
```

Todas las rutas pasan por `_get_sql_engine()`, así que cualquier error de credenciales o red se propagará desde ahí.

## Casos de uso comunes

### 1. Validar la conexión

```python
from my_agent.tools.db_tools import probar_conexion_mysql

resultado = probar_conexion_mysql()
print(resultado)
# {'status': 'ok', 'version': '8.0.39'}
```

### 2. Listar tablas disponibles

```python
from my_agent.tools.db_tools import listar_tablas_mysql

tablas = listar_tablas_mysql()
print(tablas["tablas"])
```

Pasa `schema="otra_bd"` si necesitas consultar un esquema diferente al definido en `.env`.

### 3. Cargar reseñas clasificadas a MySQL

```python
from my_agent.tools.db_tools import cargar_resenas_mysql

respuesta = cargar_resenas_mysql(
    input_file="comentarios_clasificados.xlsx",
    table_name="comentarios_clasificados",
    if_exists="replace",
)
print(respuesta["filas_cargadas"])
```

Si `input_file` es `None`, se tomará el archivo por defecto definido en `settings.DEFAULT_CLASSIFIED_OUTPUT`.

### 4. Consultar reseñas con filtros personalizados

```python
from my_agent.tools.db_tools import consultar_resenas

consulta = consultar_resenas(
    limit=10,
    clasificacion_negativa="urgente",
    country="CO",
    min_score=8.0,
    search_text="limpieza",
    search_in="positive",
    order_by="score DESC",
)
for fila in consulta["filas"]:
    print(fila["name"], fila["score"])
```

### 5. Interpretar una consulta natural

```python
from my_agent.tools.db_tools import interpretar_consulta

mensaje = "Muéstrame 15 reseñas urgentes de Colombia con mejor puntuación"
resultado = interpretar_consulta(mensaje)
print(resultado["interpretacion"])
```

### 6. Ejecutar el ETL y exportar resumen

```python
from my_agent.tools.db_tools import etl_resenas

resumen = etl_resenas(
    source_table="comentarios_clasificados",
    dest_table="resenas_etl",
    export_file="resumen_resenas.xlsx",
)
print(resumen["filas_resumen"])
```

## Manejo de errores y recomendaciones

- `_get_sql_engine()` lanza `ValueError` si faltan `MYSQL_USER`, `MYSQL_PASSWORD` o `MYSQL_DATABASE`. Verifica tu `.env`.
- Las operaciones de carga y ETL usan `engine.begin()` para transacciones cortas; ante excepciones, SQLAlchemy revertirá los cambios automáticamente.
- `consultar_resenas()` impone `limit` entre `1` y `200` para evitar consultas demasiado pesadas.
- `interpretar_consulta()` detecta palabras clave básicas (por ejemplo, "urgente", "positivos", códigos de país de dos letras) y puede necesitar ajustes si amplías el vocabulario soportado.
- `etl_resenas()` agrega una columna `score_band` con cortes en `[0, 6.5, 8.0, 10]`. Ajusta los bins si cambian los criterios de negocio.

## Pruebas sugeridas

- Prepara un entorno de pruebas con una base de datos de staging para ejecutar `cargar_resenas_mysql()` y `etl_resenas()` sin afectar producción.
- Usa `pytest` junto con `pytest-mock` o `sqlalchemy_utils.create_database` para levantar bases temporales durante tests automatizados.
- Documenta manualmente en notebooks cualquier paso de validación adicional (por ejemplo, revisar la exportación generada por `etl_resenas()`).

## Extensiones futuras

- Incorporar validaciones de esquema previo a `to_sql`.
- Añadir soporte para paginación en `consultar_resenas()`.
- Internacionalizar `interpretar_consulta()` para carpetas en inglés (`sources_en/`).

Con esta guía podrás reutilizar las herramientas de base de datos de forma consistente dentro del proyecto.
