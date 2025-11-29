import requests
import os

# Puedes configurar la URL del webhook como variable de entorno
WEBHOOK_URL = os.getenv(
    "WEBHOOK_URL",
    "urlwebhookaqui"  # Reemplaza con la URL real del webhook si no está en las variables de entorno
)


def send_webhook(data: dict):
    """Envía datos al webhook de n8n"""
    try:
        response = requests.post(
            WEBHOOK_URL,
            json=data,
            timeout=10,  # Timeout de 10 segundos
            headers={"Content-Type": "application/json"}
        )
        
        return {
            "status": response.status_code,
            "response": response.text,
            "success": response.status_code == 200
        }
    
    except requests.exceptions.Timeout:
        return {
            "error": "Timeout al conectar con el webhook",
            "success": False
        }
    except requests.exceptions.ConnectionError:
        return {
            "error": "No se pudo conectar con el webhook",
            "success": False
        }
    except Exception as e:
        return {
            "error": str(e),
            "success": False
        }