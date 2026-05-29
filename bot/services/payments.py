import logging, json
from typing import Optional, Tuple
import aiohttp
from config import MP_ACCESS_TOKEN, WEBHOOK_BASE_URL, WEBHOOK_PATH, MIN_DEPOSIT, MAX_DEPOSIT

logger = logging.getLogger(__name__)
MP_BASE_URL = "https://api.mercadopago.com"

async def create_pix_payment(user_telegram_id, valor):
    if valor < MIN_DEPOSIT or valor > MAX_DEPOSIT:
        return False, {"error": f"Valor fora do limite (R${MIN_DEPOSIT}–R${MAX_DEPOSIT})."}
    payload = {
        "transaction_amount": round(float(valor), 2),
        "description": "Depósito Equiperica7store",
        "payment_method_id": "pix",
        "notification_url": f"{WEBHOOK_BASE_URL}{WEBHOOK_PATH}",
        "payer": {"email": f"user_{user_telegram_id}@equiperica7.bot",
                  "identification": {"type": "CPF", "number": "00000000000"}},
        "metadata": {"telegram_id": str(user_telegram_id)}
    }
    headers = {
        "Authorization": f"Bearer {MP_ACCESS_TOKEN}",
        "Content-Type": "application/json",
        "X-Idempotency-Key": f"pix-{user_telegram_id}-{int(valor*100)}"
    }
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{MP_BASE_URL}/v1/payments", json=payload, headers=headers,
                                    timeout=aiohttp.ClientTimeout(total=15)) as resp:
                data = await resp.json()
                if resp.status not in (200, 201):
                    return False, {"error": data.get("message", "Erro ao criar pagamento.")}
                poi = data.get("point_of_interaction", {})
                td = poi.get("transaction_data", {})
                return True, {
                    "payment_id": str(data["id"]),
                    "status": data.get("status"),
                    "qr_code": td.get("qr_code", ""),
                    "qr_code_base64": td.get("qr_code_base64", ""),
                    "valor": valor
                }
    except Exception as e:
        logger.exception(f"Erro MP: {e}")
        return False, {"error": "Falha de conexão com gateway."}

async def get_payment_status(payment_id):
    headers = {"Authorization": f"Bearer {MP_ACCESS_TOKEN}"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{MP_BASE_URL}/v1/payments/{payment_id}", headers=headers,
                                   timeout=aiohttp.ClientTimeout(total=10)) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    return data.get("status")
    except Exception as e:
        logger.exception(f"Erro consulta {payment_id}: {e}")
    return None

def parse_webhook_payload(body):
    try:
        return json.loads(body)
    except:
        return None
