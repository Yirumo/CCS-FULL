from datetime import datetime
from config import BOT_USERNAME

def format_currency(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

def format_datetime(dt_str):
    try:
        dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
        return dt.strftime("%d/%m/%Y às %H:%M")
    except:
        return dt_str

def generate_referral_link(telegram_id):
    username = BOT_USERNAME.lstrip("@")
    return f"https://t.me/{username}?start=ref_{telegram_id}"

def build_product_message(product):
    estoque_icon = "✅" if product["estoque"] > 0 else "❌"
    return (
        f"╔══════════════════════╗\n"
        f"  ⚡ *{product['nome']}*\n"
        f"╚══════════════════════╝\n\n"
        f"💰 *Valor:* {format_currency(product['preco'])}\n"
        f"🏷️ *Tipo:* `{product['tipo'].upper()}`\n"
        f"🎖️ *Nível:* `{product['nivel']}`\n"
        f"🌍 *País:* `{product['pais']}`\n"
        f"📦 *Estoque:* {estoque_icon} `{product['estoque']} unid.`\n"
        f"📋 *Detalhes:* _{product.get('detalhes', 'N/D')}_"
    )

def build_account_message(user):
    status_icon = "✅" if user["status"] == "active" else "🚫"
    return (
        f"╔══════════════════════╗\n"
        f"  👤 *MINHA CONTA*\n"
        f"╚══════════════════════╝\n\n"
        f"🆔 *ID:* `{user['telegram_id']}`\n"
        f"👾 *Username:* @{user.get('username') or 'N/D'}\n"
        f"💰 *Saldo:* `{format_currency(user['saldo'])}`\n"
        f"🏆 *Pontos:* `{user['pontos']}`\n"
        f"👥 *Referidos:* `{user['referidos']}`\n"
        f"📅 *Membro desde:* `{format_datetime(user['data_cadastro'])}`\n"
        f"🔰 *Status:* {status_icon}"
    )

def build_stats_message(total_users, total_revenue, total_products):
    return (
        f"╔══════════════════════╗\n"
        f"  📊 *PAINEL ADMIN*\n"
        f"╚══════════════════════╝\n\n"
        f"👥 *Usuários:* `{total_users}`\n"
        f"💰 *Faturamento:* `{format_currency(total_revenue)}`\n"
        f"📦 *Produtos ativos:* `{total_products}`\n"
        f"📅 *Atualizado:* `{datetime.now().strftime('%d/%m/%Y %H:%M')}`"
    )

def safe_float(value, default=0.0):
    try:
        return float(str(value).replace(",", "."))
    except:
        return default
