# Workflow multiagente supervisado

`my_agent/agent.py` ahora organiza las herramientas en dos subagentes y reutiliza la pila y la cola de `ME3` para auditar cada delegación.

## Componentes principales

- **`agente_supervisor`**: agente raíz que conversa con la persona usuaria. Emplea la herramienta `transfer_to_agent` para decidir si entrega la consulta al agente de reseñas o al de base de datos. Antes de responder puede revisar el historial con `inspeccionar_workflow` y registrar un veredicto mediante `registrar_revision`.
- **`agente_reseñas`**: concentra `run_booking_scraper`, `clasificar_resenas` y `leer_resumen_resenas`. Se activa cuando el objetivo es obtener o clasificar comentarios.
- **`agente_mysql`**: agrupa las utilidades de infraestructura (`probar_conexion_mysql`, `listar_tablas_mysql`, `cargar_resenas_mysql`, `consultar_resenas`, `interpretar_consulta`, `etl_resenas`) para cualquier operación sobre la base de datos.

Cada subagente cuenta con callbacks que añaden la entrada a una **pila LIFO** (`Pilareseñas`) y la salida a una **cola FIFO** (`ColaRespuestas`). De esta forma se replica el patrón del ejercicio `ME3` pero aplicado al ruteo de herramientas.

## Herramientas disponibles para el supervisor

| Tool | Uso | Detalle |
|------|-----|---------|
| `transfer_to_agent` | Delegación | Solicita al ADK cambiar el control a `agente_reseñas` o `agente_mysql`. |
| `inspeccionar_workflow` | Auditoría | Devuelve un snapshot con las últimas solicitudes, respuestas y revisiones. |
| `registrar_revision` | Control | Permite marcar cada resultado como `aprobado`, `rechazado` u `observacion`. |
| Herramientas de tokens | Métricas | `get_token_usage_summary`, `reset_token_usage`, `configure_token_pricing`. |

## Ejecución sugerida

```bash
adk run my_agent/agent.py
```

Flujo recomendado dentro de la sesión:

1. El supervisor analiza la petición y, si necesita ayuda, ejecuta `transfer_to_agent` indicando `agente_reseñas` o `agente_mysql`.
2. Tras la delegación, utiliza `inspeccionar_workflow` para confirmar la respuesta registrada.
3. Emite el veredicto con `registrar_revision`.
4. Presenta la conclusión al usuario.

Así se mantiene un ciclo de control similar al de `ME3`, pero con agentes especializados que permiten seleccionar la herramienta adecuada con menos ambigüedad.
