import asyncio, logging, sys, json
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
import database as db
from config import BOT_TOKEN, WEBHOOK_HOST, WEBHOOK_PORT, WEBHOOK_PATH, TX_APPROVED
from handlers import router
from services.payments import parse_webhook_payload, get_payment_status
from utils.helpers import format_currency

logging.basicConfig(level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout), logging.FileHandler("bot.log", encoding="utf-8")])
logger = logging.getLogger(__name__)

bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN))
storage = MemoryStorage()
dispatcher = Dispatcher(storage=storage)
dispatcher.include_router(router)

async def handle_mp_webhook(request: web.Request):
    try:
        body = await request.read()
        payload = parse_webhook_payload(body)
        if not payload:
            return web.Response(status=400, text="Invalid payload")
        notif_type = payload.get("type") or payload.get("action", "")
        notif_data = payload.get("data", {})
        if notif_type not in ("payment", "payment.updated"):
            return web.Response(status=200, text="OK")
        payment_id = str(notif_data.get("id", ""))
        if not payment_id:
            return web.Response(status=200, text="OK")
        status = await get_payment_status(payment_id)
        if status == "approved":
            tx = db.get_transaction_by_payment_id(payment_id)
            if not tx or tx["status"] == TX_APPROVED:
                return web.Response(status=200, text="OK")
            db.update_transaction_status(payment_id, TX_APPROVED)
            conn = db.get_connection()
            user_row = conn.execute("SELECT telegram_id FROM users WHERE id = ?", (tx["user_id"],)).fetchone()
            conn.close()
            if not user_row:
                return web.Response(status=200, text="OK")
            telegram_id = user_row["telegram_id"]
            valor = tx["valor"]
            novo_saldo = db.update_saldo(telegram_id, valor)
            from services.referrals import process_deposit_commission
            afiliado_id = process_deposit_commission(telegram_id, valor)
            if afiliado_id:
                comissao = round(valor * 0.10, 2)
                try:
                    await bot.send_message(afiliado_id,
                        f"💰 *Comissão recebida!* `{format_currency(comissao)}` 🎉", parse_mode="Markdown")
                except:
                    pass
            try:
                await bot.send_message(telegram_id,
                    f"✅ *Pagamento confirmado!*\n\n💰 `{format_currency(valor)}`\n"
                    f"💳 Novo saldo: `{format_currency(novo_saldo)}`\n\nBoas compras! 🔥", parse_mode="Markdown")
            except Exception as e:
                logger.error(f"Erro ao notificar {telegram_id}: {e}")
        return web.Response(status=200, text="OK")
    except Exception as e:
        logger.exception(f"Erro webhook: {e}")
        return web.Response(status=500, text="Error")

async def handle_health(request: web.Request):
    return web.Response(text="OK", status=200)

async def on_startup(app):
    db.init_db()
    me = await bot.get_me()
    logger.info(f"Bot: @{me.username} | Webhook: {WEBHOOK_HOST}:{WEBHOOK_PORT}{WEBHOOK_PATH}")

async def on_shutdown(app):
    await bot.session.close()

async def run_polling():
    db.init_db()
    me = await bot.get_me()
    logger.info(f"Polling: @{me.username}")
    await dispatcher.start_polling(bot, allowed_updates=["message", "callback_query", "inline_query"])

def run_webhook_server():
    app = web.Application()
    app.router.add_post(WEBHOOK_PATH, handle_mp_webhook)
    app.router.add_get("/health", handle_health)
    app.on_startup.append(on_startup)
    app.on_shutdown.append(on_shutdown)
    async def start_polling(app):
        asyncio.create_task(dispatcher.start_polling(bot, allowed_updates=["message","callback_query","inline_query"]))
    app.on_startup.append(start_polling)
    web.run_app(app, host=WEBHOOK_HOST, port=WEBHOOK_PORT)

if __name__ == "__main__":
    if "--webhook" in sys.argv:
        run_webhook_server()
    else:
        asyncio.run(run_polling())
