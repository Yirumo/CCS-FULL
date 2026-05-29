import os
from dotenv import load_dotenv
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "SEU_TOKEN_AQUI")
ADMIN_IDS = list(map(int, os.getenv("ADMIN_IDS", "123456789").split(",")))
MP_ACCESS_TOKEN = os.getenv("MP_ACCESS_TOKEN", "SEU_TOKEN_MP_AQUI")
MP_WEBHOOK_SECRET = os.getenv("MP_WEBHOOK_SECRET", "SEU_SECRET_AQUI")
WEBHOOK_BASE_URL = os.getenv("WEBHOOK_BASE_URL", "https://seudominio.com")
DATABASE_PATH = os.getenv("DATABASE_PATH", "database.db")
REFERRAL_COMMISSION_PERCENT = float(os.getenv("REFERRAL_COMMISSION_PERCENT", "10"))
FLOOD_RATE_LIMIT = int(os.getenv("FLOOD_RATE_LIMIT", "5"))
FLOOD_WINDOW_SECONDS = int(os.getenv("FLOOD_WINDOW_SECONDS", "5"))
WEBHOOK_HOST = os.getenv("WEBHOOK_HOST", "0.0.0.0")
WEBHOOK_PORT = int(os.getenv("WEBHOOK_PORT", "8080"))
WEBHOOK_PATH = "/webhook"
BOT_NAME = "Equiperica7store"
BOT_USERNAME = os.getenv("BOT_USERNAME", "@SeuBot")
SUPPORT_LINK = os.getenv("SUPPORT_LINK", "https://t.me/suporte")
OWNER_LINK = os.getenv("OWNER_LINK", "https://t.me/dono")
MIN_DEPOSIT = float(os.getenv("MIN_DEPOSIT", "10.0"))
MAX_DEPOSIT = float(os.getenv("MAX_DEPOSIT", "5000.0"))
STATUS_ACTIVE = "active"
STATUS_BANNED = "banned"
TX_PENDING = "pending"
TX_APPROVED = "approved"
TX_REJECTED = "rejected"
TX_MANUAL_PENDING = "manual_pending"
