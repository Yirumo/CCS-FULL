import logging
import database as db
from config import REFERRAL_COMMISSION_PERCENT
from utils.helpers import generate_referral_link, format_currency

logger = logging.getLogger(__name__)

def process_new_user(telegram_id, ref_param):
    if not ref_param or not ref_param.startswith("ref_"):
        return None
    try:
        referrer_telegram_id = int(ref_param.replace("ref_", ""))
    except ValueError:
        return None
    if referrer_telegram_id == telegram_id:
        return None
    referrer = db.get_user(referrer_telegram_id)
    if not referrer:
        return None
    new_user = db.get_user(telegram_id)
    if not new_user:
        return None
    db.create_referral(afiliado_id=referrer["id"], indicado_id=new_user["id"])
    return referrer_telegram_id

def process_deposit_commission(depositor_telegram_id, valor_depositado):
    return db.pay_referral_commission(
        indicado_telegram_id=depositor_telegram_id,
        deposit_valor=valor_depositado,
        commission_percent=REFERRAL_COMMISSION_PERCENT
    )

def build_referral_message(telegram_id):
    user = db.get_user(telegram_id)
    if not user:
        return "❌ Usuário não encontrado."
    stats = db.get_referral_stats(user["id"])
    link = generate_referral_link(telegram_id)
    return (
        f"╔══════════════════════╗\n"
        f"  👥 *PROGRAMA DE AFILIADOS*\n"
        f"╚══════════════════════╝\n\n"
        f"🔗 *Seu link único:*\n`{link}`\n\n"
        f"📊 *Suas estatísticas:*\n"
        f"├ 👤 Indicados: `{stats['total']}`\n"
        f"├ 💰 Comissões: `{format_currency(stats['total_comissao'])}`\n"
        f"└ 📈 Taxa: `{REFERRAL_COMMISSION_PERCENT}%` por depósito\n\n"
        f"💡 Compartilhe seu link e ganhe *{REFERRAL_COMMISSION_PERCENT}%* de cada depósito! 🚀"
    )
