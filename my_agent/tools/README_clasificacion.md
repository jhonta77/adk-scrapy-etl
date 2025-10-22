# classification_tools – Guía completa

Este README documenta las utilidades de clasificación de reseñas ubicadas en `my_agent/tools/classification_tools.py`. Aquí encontrarás requisitos, procesos, estructura de funciones y ejemplos para reutilizar el flujo de etiquetado tanto en notebooks como en agentes.

## Requisitos previos

- **Python** ≥ 3.9 con las dependencias generales del proyecto instaladas (`pandas`).
- Archivos de reseñas generados por el scraper (`DEFAULT_SCRAPE_OUTPUT`) o un dataset compatible con columnas de texto positivo/negativo.
- Configuración consistente con `my_agent/settings.py`, que define las rutas por defecto:
  - `DEFAULT_SCRAPE_OUTPUT`: archivo fuente (por ejemplo `my_agent/my_agent/classified_reviews.xlsx` según tu estructura).
  - `DEFAULT_CLASSIFIED_OUTPUT`: archivo donde se guardará la versión etiquetada.

> Ajusta estas rutas en `settings.py` si cambias la ubicación de los archivos.

## Visión general de funciones

| Función | Entradas clave | Salida | Descripción | Dependencias internas |
|---------|----------------|--------|-------------|------------------------|
| `_clasificacion_negativa(texto)` | Texto negativo individual | String (`urgente`, `grave`, `normal`) | Clasifica comentarios negativos según palabras clave. | — |
| `_clasificacion_positiva(texto)` | Texto positivo individual | String (`memorable`, `interesante`, `normal`) | Clasifica comentarios positivos según palabras clave. | — |
| `clasificar_resenas(input_file=None, output_file=None)` | Archivo fuente opcional, archivo destino opcional | Dict con archivo generado, totales y recuentos | Lee reseñas, detecta columnas de texto positivo/negativo, aplica clasificación y guarda el resultado. | `_clasificacion_negativa`, `_clasificacion_positiva` |
| `leer_resumen_resenas(input_file=None, limite=5)` | Archivo origen opcional, límite de ejemplos | Dict con metadatos, ejemplos y resumen de clases | Inspecciona el archivo de reseñas (clasificado o crudo) y devuelve un resumen rápido. | — |

### Flujo de trabajo recomendado

```
copy/scrape reviews → clasificar_resenas() → archivo etiquetado → leer_resumen_resenas()
```

- `_clasificacion_negativa` y `_clasificacion_positiva` se usan internamente al llamar `clasificar_resenas`.
- `leer_resumen_resenas` puede consumir tanto el archivo etiquetado producido anteriormente como el original del scraper.

## Funcionamiento detallado

### Clasificación negativa (`_clasificacion_negativa`)

1. Normaliza el texto a minúsculas, trata valores vacíos como `normal`.
2. Busca tokens de alta gravedad (`urgente`) como “peligro”, “insalubre”, “nunca volver”.
3. Si no encuentra urgentes, busca tokens de severidad media (`grave`) como “muy mal”, “averia”, “ruido”.
4. Todo lo demás se etiqueta `normal`.

### Clasificación positiva (`_clasificacion_positiva`)

1. Normaliza texto y toma vacíos como `normal`.
2. Detecta palabras asociadas a experiencias sobresalientes (`memorable`): “inolvidable”, “perfect”, “increible”, etc.
3. Si no hay coincidencias memorables, busca tokens positivos comunes (`interesante`): “agrad”, “limpio”, “recomen”.
4. Sin coincidencias → `normal`.

### `clasificar_resenas`

- **Origen**: usa `DEFAULT_SCRAPE_OUTPUT` cuando `input_file` es `None`; admite `.csv` y `.xlsx`.
- **Detección de columnas**: busca automáticamente nombres que contengan `positivo/positive` o `negativo/negative`. Si no encuentra una columna, pre-llena la clasificación con `normal`.
- **Salida**: guarda en `DEFAULT_CLASSIFIED_OUTPUT` (o el archivo indicado) respetando extensión `.csv` o `.xlsx`.
- **Resumen**: devuelve recuentos (`Counter`) para cada etiqueta negativa y positiva junto con el total de registros.

### `leer_resumen_resenas`

- Escoge la fuente en este orden:
  1. `input_file` explícito.
  2. Archivo clasificado (`DEFAULT_CLASSIFIED_OUTPUT`) si existe.
  3. Archivo crudo (`DEFAULT_SCRAPE_OUTPUT`).
- Lee el archivo (`csv` o `xlsx`) y arma:
  - Lista de hasta `limite` ejemplos (por defecto 5) en formato diccionario.
  - Recuento de las columnas `clasificacion_negativa` y `clasificacion_positiva` si están presentes.
- Ideal para presentar resultados rápidos en una respuesta de agente.

## Ejemplos de uso

### 1. Clasificar reseñas con rutas por defecto

```python
from my_agent.tools.classification_tools import clasificar_resenas

resultado = clasificar_resenas()
print(f"Archivo generado: {resultado['archivo']}")
print("Distribución de negativos:", resultado['negativos'])
print("Distribución de positivos:", resultado['positivos'])
```

### 2. Clasificar un archivo específico y guardar como CSV

```python
from my_agent.tools.classification_tools import clasificar_resenas

salida = clasificar_resenas(
    input_file="mis_datos/resenas_raw.xlsx",
    output_file="mis_datos/resenas_etiquetadas.csv",
)
print(salida["total_registros"])
```

### 3. Leer un resumen de las reseñas clasificadas

```python
from my_agent.tools.classification_tools import leer_resumen_resenas

resumen = leer_resumen_resenas(limite=10)
print("Archivo:", resumen["archivo"])
print("Resumen:", resumen["resumen"])
for ejemplo in resumen["ejemplos"]:
    print(ejemplo["name"], ejemplo.get("clasificacion_negativa"))
```

### 4. Integrar con agentes

Dentro de un `agent.py`, puedes usar estos helpers para responder solicitudes:

```python
from my_agent.tools.classification_tools import clasificar_resenas, leer_resumen_resenas

def handle_classification_flow():
    clasificar_resenas()
    return leer_resumen_resenas(limite=5)
```

## Buenas prácticas y notas

- **Preprocesamiento**: si tienes columnas con textos mezclados (por ejemplo, `comentarios` sin separar en positivo/negativo), considera dividirlas antes de usar estas funciones o ajusta los detectores de columnas.
- **Tokenización flexible**: Los tokens de clasificación se buscan con `in` (substrings). Esto permite capturar variaciones (“horrible”, “horriblemente”), pero también puede marcar falsos positivos. Ajusta las listas si tus datos lo requieren.
- **Internacionalización**: Actualmente solo se incluyen palabras clave en español. Para datasets en inglés u otro idioma, extiende las listas de tokens o crea variantes localizadas.
- **Persistencia**: El archivo de salida se sobrescribe según la ruta. Usa el parámetro `output_file` si deseas mantener versiones históricas.
- **Control de calidad**: Revisa manualmente una muestra de las reseñas clasificadas para validar el desempeño del heurístico y ajustar tokens.

## Pruebas sugeridas

- Crear un dataset sintético con frases representativas y verificar las etiquetas esperadas mediante tests con `pytest`.
- Verificar que `clasificar_resenas()` maneja archivos sin columnas positivas/negativas agregando asserts sobre los valores `normal`.
- Añadir pruebas para `leer_resumen_resenas()` con diferentes valores de `limite` y extensiones de archivo.

## Próximas mejoras posibles

- Incluir pesos o reglas basadas en modelos NLP (por ejemplo, `transformers`) manteniendo el heurístico como fallback rápido.
- Parametrizar la lista de tokens a través de un archivo de configuración o base de datos para facilitar ajustes sin tocar código.
- Internacionalizar mensajes y listas para la variante `sources_en/` del curso.

Con esta referencia tienes una guía meticulosa para reutilizar o extender las herramientas de clasificación dentro del proyecto.
