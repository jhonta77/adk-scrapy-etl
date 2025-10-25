from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
import requests
import json
import os

app = FastAPI(
    title="ADK ↔ n8n Bridge API",
    description="Puente de comunicación entre el agente ADK y n8n",
    version="1.0.0"
)

# --- Configuración global ---
# URL de tu webhook en n8n (reemplázala con la tuya)
N8N_WEBHOOK_URL = os.getenv(
    "N8N_WEBHOOK_URL",
    "https://34.39.195.54.sslip.io/webhook/adk-bridge"
)

# --- Endpoint de salud ---
@app.get("/")
def root():
    return {"status": "online", "message": "ADK Bridge API funcionando correctamente 🚀"}

# --- Endpoint para enviar instrucciones del ADK a n8n ---
@app.post("/send-to-n8n")
async def send_to_n8n(request: Request):
    """
    Recibe instrucciones del agente ADK y las reenvía al webhook de n8n.
    El cuerpo debe ser un JSON con los campos requeridos por el flujo de n8n.
    """
    try:
        instruction = await request.json()

        # Validación básica
        if not isinstance(instruction, dict):
            raise HTTPException(status_code=400, detail="El cuerpo debe ser un JSON válido")

        # Registrar en consola
        print("📩 Instrucción recibida del ADK:")
        print(json.dumps(instruction, indent=2, ensure_ascii=False))

        # Enviar a n8n
        response = requests.post(N8N_WEBHOOK_URL, json=instruction, timeout=60)

        # Registrar respuesta
        print("📤 Respuesta de n8n:", response.status_code)
        try:
            n8n_response = response.json()
        except Exception:
            n8n_response = {"text": response.text}

        return {
            "status": "success",
            "sent_to": N8N_WEBHOOK_URL,
            "n8n_status": response.status_code,
            "n8n_response": n8n_response
        }

    except Exception as e:
        print("❌ Error en /send-to-n8n:", str(e))
        raise HTTPException(status_code=500, detail=str(e))


# --- Endpoint opcional: recibir datos desde n8n hacia el ADK ---
@app.post("/receive-from-n8n")
async def receive_from_n8n(request: Request):
    """
    Permite que n8n envíe resultados, logs o notificaciones de vuelta al agente ADK.
    (Por ejemplo: cuando termina un flujo, puede avisar con datos procesados)
    """
    try:
        payload = await request.json()
        print("📨 Datos recibidos desde n8n:")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return {"status": "received", "data": payload}

    except Exception as e:
        print("❌ Error en /receive-from-n8n:", str(e))
        raise HTTPException(status_code=500, detail=str(e))


# --- Manejo global de errores ---
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(status_code=500, content={"error": str(exc)})
