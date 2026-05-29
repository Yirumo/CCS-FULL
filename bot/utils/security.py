import time, re, logging
from collections import defaultdict
from functools import wraps
from aiogram import types
from config import FLOOD_RATE_LIMIT, FLOOD_WINDOW_SECONDS, ADMIN_IDS, STATUS_BANNED
from database import get_user

logger = logging.getLogger(__name__)
_flood_cache = defaultdict(list)

def is_flooding(user_id):
    now = time.time()
    _flood_cache[user_id] = [t for t in _flood_cache[user_id] if now - t < FLOOD_WINDOW_SECONDS]
    if len(_flood_cache[user_id]) >= FLOOD_RATE_LIMIT:
        return True
    _flood_cache[user_id].append(now)
    return False

def anti_flood(func):
    @wraps(func)
    async def wrapper(message: types.Message, *args, **kwargs):
        if is_flooding(message.from_user.id):
            await message.answer("⚠️ *Devagar!* Aguarde alguns segundos.", parse_mode="Markdown")
            return
        return await func(message, *args, **kwargs)
    return wrapper

def anti_flood_callback(func):
    @wraps(func)
    async def wrapper(callback: types.CallbackQuery, *args, **kwargs):
        if is_flooding(callback.from_user.id):
            await callback.answer("⚠️ Devagar! Aguarde um momento.", show_alert=True)
            return
        return await func(callback, *args, **kwargs)
    return wrapper

def require_admin(func):
    @wraps(func)
    async def wrapper(message: types.Message, *args, **kwargs):
        if message.from_user.id not in ADMIN_IDS:
            await message.answer("🚫 *Acesso negado.*", parse_mode="Markdown")
            return
        return await func(message, *args, **kwargs)
    return wrapper

def check_banned(func):
    @wraps(func)
    async def wrapper(message: types.Message, *args, **kwargs):
        user = get_user(message.from_user.id)
        if user and user["status"] == STATUS_BANNED:
            await message.answer("🚫 *Sua conta está suspensa.*", parse_mode="Markdown")
            return
        return await func(message, *args, **kwargs)
    return wrapper

def validate_valor(valor_str):
    try:
        valor = float(str(valor_str).replace(",", ".").strip())
        if valor <= 0:
            return False, "O valor deve ser maior que zero."
        if valor > 50000:
            return False, "Valor acima do limite."
        return True, round(valor, 2)
    except ValueError:
        return False, "Valor inválido. Use números (ex: 50 ou 50.00)."

def validate_product_id(pid_str):
    try:
        pid = int(pid_str.strip())
        if pid <= 0:
            return False, "ID inválido."
        return True, pid
    except ValueError:
        return False, "ID deve ser número inteiro."

def sanitize_text(text, max_len=500):
    text = text.strip()
    text = re.sub(r"[<>\"'%;()&+]", "", text)
    return text[:max_len]

def validate_telegram_id(tid_str):
    try:
        return True, int(tid_str.strip())
    except ValueError:
        return False, "Telegram ID inválido."
