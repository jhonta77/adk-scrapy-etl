# Workflow del agente ADK conectado a n8n

Este documento describe la arquitectura del agente definido en `my_agent/agent.py`, detalla la funcionalidad de sus herramientas y explica la integracion con un flujo de n8n mediante la API puente disponible en `my_agent/app.py`.

## Vision general
- El agente raiz (`root_agent`) usa el modelo `gemini-2.5-flash` y conversa con la persona usuaria para coordinar todo el pipeline de resenas del hotel Street 50.
- Las herramientas cubren scraping, clasificacion, analitica sobre MySQL y control de consumo de tokens. Todas se registran como `FunctionTool`.
- Una API FastAPI actua como puente HTTP entre ADK y n8n, permitiendo enviar instrucciones a un webhook y recibir callbacks opcionales.
- La combinacion ADK + n8n habilita un flujo donde el LLM decide y n8n ejecuta automatizaciones e integraciones externas.

## Componentes principales

### Agente y herramientas (`my_agent/agent.py`)
- `scrape_tool`: expone el scraper de Booking (`BookingReviewScraper`) con parametros para limite de resenas, modo headless y archivo de salida.
- `clasificar_resenas` y `leer_resumen_resenas`: aplican reglas heuristicas a los textos para etiquetar impacto negativo/positivo y generar resuenes rapidos.
- `probar_conexion_mysql`, `listar_tablas_mysql`, `cargar_resenas_mysql`, `consultar_resenas`, `interpretar_consulta`, `etl_resenas`: encapsulan operaciones de base de datos con SQLAlchemy y pandas.
- `get_token_usage_summary`, `reset_token_usage`, `configure_token_pricing`: exponen el tracker de tokens definido en `utils/token_tracker.py`.
- El callback `after_model_callback=_registrar_tokens` registra cada respuesta del LLM para mantener trazabilidad de tokens por invocacion.

### Herramientas de datos
- `tools/scrape_tools.py`: asegura destinos validos y guarda siempre en Excel.
- `tools/classification_tools.py`: detecta columnas positivas/negativas en CSV o Excel y construye contadores de impacto.
- `tools/db_tools.py`: usa variables de entorno para conectarse a MySQL, mover datasets, generar resuenes y ejecutar consultas con filtros dinamicos.
- `settings.py`: centraliza rutas por defecto y la URL objetivo de Booking.

### Token tracker (`utils/token_tracker.py`)
- Usa `dataclasses` para registrar timestamp, agente, tokens, modelo e `invocation_id`.
- Calcula costos estimados segun los valores configurados con `configure_token_pricing`.
- Permite limpiar el historico (`reset_token_usage`) y consultar metricas acumuladas (`get_token_usage_summary`).

### Puente con n8n (`my_agent/app.py`)
- API FastAPI con tres endpoints:
  - `GET /`: health-check basico.
  - `POST /send-to-n8n`: recibe un JSON del agente y lo reenvia al webhook configurado en n8n usando `requests`.
  - `POST /receive-from-n8n`: punto opcional para que n8n envie resultados o estados de vuelta al agente.
- La variable `N8N_WEBHOOK_URL` define el webhook de destino; puede cargarse desde el entorno o desde `my_agent/.env`.

## Tecnologias y dependencias
- Google ADK (`google.adk.*`) para agentes, herramientas y callbacks.
- Modelo conversacional `gemini-2.5-flash`.
- FastAPI y Uvicorn para la API puente.
- Requests como cliente HTTP hacia n8n.
- pandas y SQLAlchemy (`pymysql`) para el pipeline de datos.
- python-dotenv para cargar variables desde `.env`.
- Scraper personalizado (`scrapy2.BookingReviewScraper`).

## Configuracion previa
1. **Entorno Python**: crear un virtualenv e instalar las dependencias del proyecto (ADK, FastAPI, pandas, SQLAlchemy, etc.).
2. **Variables de entorno**:
   - `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`: requeridas por las herramientas de base de datos.
   - `N8N_WEBHOOK_URL`: URL del webhook que expone el flujo de n8n (por defecto `https://34.39.195.54.sslip.io/webhook/adk-bridge`).
   - Los valores pueden declararse en `my_agent/.env` para cargarlos automaticamente.
3. **n8n**: crear un flujo con un nodo Webhook (POST) que reciba el JSON enviado desde `/send-to-n8n` y, si se desea, un nodo HTTP Request que apunte a `/receive-from-n8n` para callbacks.
4. **MySQL**: verificar que el usuario tenga permisos de escritura (las herramientas usan `to_sql(..., if_exists="replace")` y `etl_resenas` crea tablas resumen).

## Puesta en marcha
1. **Ejecutar el agente ADK**:
   ```bash
   adk run my_agent/agent.py
   ```
   El agente explica su plan antes de cada herramienta y pregunta si debe ejecutar el scraper en modo headless.

2. **Iniciar la API puente** (en paralelo):
   ```bash
   uvicorn my_agent.app:app --host 0.0.0.0 --port 8000 --reload
   ```
   El endpoint `POST /send-to-n8n` quedara disponible para reenviar instrucciones al flujo.

3. **Configurar n8n**:
   - Nodo **Webhook** (metodo POST) para recibir el payload.
   - Nodos posteriores segun la tarea (por ejemplo cargar archivos, notificar, ejecutar RPA).
   - Opcional: nodo **HTTP Request** hacia `http://<host-del-bridge>:8000/receive-from-n8n` para reportar resultados.

## Flujo operativo con n8n
1. La persona usuaria conversa con el agente. Si necesita automatizar algo externo, el agente genera o solicita un JSON con los campos esperados por n8n.
2. El JSON se envia a `/send-to-n8n` desde una herramienta, un script auxiliar o una llamada manual.
3. La API puente reenvia el mensaje al webhook de n8n y devuelve el `status_code` y el cuerpo de la respuesta.
4. n8n ejecuta su flujo (integraciones, tareas RPA, notificaciones, etc.).
5. Si se habilito el callback, n8n realiza un POST a `/receive-from-n8n` con el resultado final para que el agente lo consuma o lo muestre.

**Ejemplo de payload hacia `/send-to-n8n`:**
```json
{
  "accion": "generar_reporte",
  "archivo": "booking_reviews.xlsx",
  "destino": "drive:carpeta-reportes",
  "metadata": {
    "solicitado_por": "operaciones",
    "comentarios": "incluir solo resenas urgentes"
  }
}
```
n8n puede utilizar estos campos para decidir ramas, ejecutar integraciones o lanzar notificaciones.

## Casos de uso recomendados
- **Obtencion y clasificacion de resenas**: ejecutar `scrape_tool` y luego `clasificar_resenas` para obtener un dataset etiquetado.
- **Lectura rapida**: `leer_resumen_resenas` ofrece ejemplos y contadores sin abrir el archivo completo.
- **Consultas conversacionales**: `interpretar_consulta` traduce lenguaje natural en filtros para `consultar_resenas`, util cuando no se conoce SQL.
- **Persistencia y ETL**: `cargar_resenas_mysql` y `etl_resenas` dejan la informacion lista en MySQL para dashboards o BI.
- **Control de costos**: `get_token_usage_summary` y `configure_token_pricing` permiten monitorear el uso de tokens durante la sesion.
- **Automatizacion externa**: combinar los resultados del agente con n8n para generar reportes programados, alertas o integraciones con otros sistemas.

## Buenas practicas
- Confirmar con la persona usuaria antes de lanzar el scraper y documentar en la respuesta final cualquier accion delegada a n8n.
- Revisar los logs de la API puente para diagnosticar errores de red o timeouts.
- Mantener `N8N_WEBHOOK_URL` y las credenciales de MySQL fuera del repositorio (usar `.env` o gestores de secretos).
- Limitar el numero de filas en `consultar_resenas` para evitar respuestas muy extensas y optimizar el consumo de tokens.

Con esta arquitectura el agente concentra la logica y la interaccion con la persona usuaria, mientras que n8n ejecuta tareas automatizadas con trazabilidad y control del consumo de recursos.
