from __future__ import annotations

from typing import Dict, Optional

from google.adk.agents.callback_context import CallbackContext
from google.adk.agents.llm_agent import Agent
from google.adk.models.llm_response import LlmResponse
from google.adk.tools import FunctionTool

from .tools.scrape_tools import run_booking_scraper
from .tools.classification_tools import clasificar_resenas, leer_resumen_resenas
from .tools.db_tools import (
    cargar_resenas_mysql,
    consultar_resenas,
    etl_resenas,
    interpretar_consulta,
    listar_tablas_mysql,
    probar_conexion_mysql,
)
from .utils.token_tracker import (
    configure_token_pricing,
    get_token_usage_summary,
    reset_token_usage,
    token_tracker,
)


def _registrar_tokens(
    callback_context: CallbackContext,
    response: Optional[LlmResponse] = None,
    **_: object,
) -> None:
    """Mantiene la trazabilidad del consumo de tokens del agente."""
    if response is None:
        return
    token_tracker.log_usage(ctx=callback_context, response=response, model="gemini-2.5-flash")


def scrape_tool(
    limite: int = 100,
    headless: bool = True,
    output_file: Optional[str] = None,
) -> Dict[str, str]:
    """Wrapper para exponer el scraper con el nombre `scrape_tool`."""
    return run_booking_scraper(limite=limite, headless=headless, output_file=output_file)


scrape_tool_fn = FunctionTool(scrape_tool)
classify_tool = FunctionTool(clasificar_resenas)
read_tool = FunctionTool(leer_resumen_resenas)

ping_tool = FunctionTool(probar_conexion_mysql)
show_tables_tool = FunctionTool(listar_tablas_mysql)
load_tool = FunctionTool(cargar_resenas_mysql)
query_tool = FunctionTool(consultar_resenas)
interpret_tool = FunctionTool(interpretar_consulta)
etl_tool = FunctionTool(etl_resenas)

token_summary_tool = FunctionTool(get_token_usage_summary)
token_reset_tool = FunctionTool(reset_token_usage)
token_pricing_tool = FunctionTool(configure_token_pricing)


root_agent = Agent(
    model="gemini-2.5-flash",
    name="agente_resenas",
    description=(
        "Gestiona de extremo a extremo el pipeline de resenas del Hotel Boutique Street 50 "
        "usando herramientas de scraping, clasificacion y base de datos."
    ),
    instruction=(
        "Eres responsable del proceso completo de resenas. Antes de ejecutar `scrape_tool`, confirma siempre si la "
        "persona usuaria desea ver la ejecucion del navegador: si responde que si, usa `headless=False`; si responde que "
        "no, usa `headless=True`. Usa `scrape_tool` para extraer datos, "
        "`clasificar_resenas` para etiquetar los comentarios y `leer_resumen_resenas` cuando necesites un resumen. "
        "Para persistir o analizar informacion recurre a `probar_conexion_mysql`, `listar_tablas_mysql`, "
        "`cargar_resenas_mysql`, `consultar_resenas`, `interpretar_consulta` y `etl_resenas`. Explica el plan antes de "
        "ejecutar cada herramienta y resume los resultados al finalizar."
    ),
    tools=[
        scrape_tool_fn,
        classify_tool,
        read_tool,
        ping_tool,
        show_tables_tool,
        load_tool,
        query_tool,
        interpret_tool,
        etl_tool,
        token_summary_tool,
        token_reset_tool,
        token_pricing_tool,
    ],
    after_model_callback=_registrar_tokens,
)
