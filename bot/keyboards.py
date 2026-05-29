from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from config import SUPPORT_LINK, OWNER_LINK

def kb_main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🛒 Comprar", callback_data="menu_comprar"),
         InlineKeyboardButton(text="👤 Minha Conta", callback_data="menu_conta")],
        [InlineKeyboardButton(text="💳 Adicionar Saldo", callback_data="menu_deposito"),
         InlineKeyboardButton(text="👥 Afiliados", callback_data="menu_afiliados")],
        [InlineKeyboardButton(text="🆘 Suporte", url=SUPPORT_LINK),
         InlineKeyboardButton(text="👑 Dono", url=OWNER_LINK)],
    ])

def kb_categorias(tipos):
    emoji_map = {"bin":"💳","banco":"🏦","cc":"🔐","fullz":"📋","conta":"🏧","dump":"📀"}
    buttons = []
    for tipo in tipos:
        emoji = emoji_map.get(tipo.lower(), "📦")
        buttons.append([InlineKeyboardButton(text=f"{emoji} {tipo.upper()}", callback_data=f"cat_{tipo}")])
    buttons.append([InlineKeyboardButton(text="🔙 Voltar", callback_data="menu_main")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def kb_niveis(tipo, niveis):
    emoji_map = {"CLASSIC":"⚪","GOLD":"🟡","PLATINUM":"🔵","BLACK":"⚫","INFINITE":"💎","BUSINESS":"🏢","CORPORATE":"🏛️"}
    buttons = []
    for nivel in niveis:
        emoji = emoji_map.get(nivel.upper(), "🔹")
        buttons.append([InlineKeyboardButton(text=f"{emoji} {nivel}", callback_data=f"nivel_{tipo}_{nivel}")])
    buttons.append([InlineKeyboardButton(text="🔙 Categorias", callback_data="menu_comprar")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def kb_produtos(produtos):
    buttons = []
    for p in produtos:
        label = f"💳 #{p['id']} — R${p['preco']:.2f} | {p['pais']} | Estq: {p['estoque']}"
        buttons.append([InlineKeyboardButton(text=label, callback_data=f"prod_{p['id']}")])
    buttons.append([InlineKeyboardButton(text="🔙 Voltar", callback_data="menu_comprar")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)

def kb_confirmar_compra(product_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Confirmar Compra", callback_data=f"buy_{product_id}"),
         InlineKeyboardButton(text="❌ Cancelar", callback_data="menu_comprar")]
    ])

def kb_deposito():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚡ Pix Automático", callback_data="dep_auto"),
         InlineKeyboardButton(text="📷 Pix Manual", callback_data="dep_manual")],
        [InlineKeyboardButton(text="🔙 Voltar", callback_data="menu_main")]
    ])

def kb_valores_deposito():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="R$ 20", callback_data="val_20.0"),
         InlineKeyboardButton(text="R$ 50", callback_data="val_50.0"),
         InlineKeyboardButton(text="R$ 100", callback_data="val_100.0")],
        [InlineKeyboardButton(text="R$ 200", callback_data="val_200.0"),
         InlineKeyboardButton(text="R$ 500", callback_data="val_500.0"),
         InlineKeyboardButton(text="✏️ Outro valor", callback_data="val_custom")],
        [InlineKeyboardButton(text="🔙 Voltar", callback_data="menu_deposito")]
    ])

def kb_admin_manual_payment(payment_id, user_telegram_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Aprovar", callback_data=f"adm_ap_{payment_id}_{user_telegram_id}"),
         InlineKeyboardButton(text="❌ Rejeitar", callback_data=f"adm_rj_{payment_id}_{user_telegram_id}")]
    ])

def kb_voltar_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🏠 Menu Principal", callback_data="menu_main")]
    ])

def kb_conta(user_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📊 Histórico", callback_data="conta_historico"),
         InlineKeyboardButton(text="👥 Afiliados", callback_data="menu_afiliados")],
        [InlineKeyboardButton(text="💳 Depositar", callback_data="menu_deposito"),
         InlineKeyboardButton(text="🏠 Menu", callback_data="menu_main")]
    ])
