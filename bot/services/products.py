import logging
import database as db
from utils.helpers import format_currency

logger = logging.getLogger(__name__)

def get_available_tipos():
    products = db.get_all_products(only_active=True)
    return list(dict.fromkeys(p["tipo"] for p in products if p["estoque"] > 0))

def get_available_niveis(tipo):
    products = db.get_products_by_tipo(tipo)
    return list(dict.fromkeys(p["nivel"] for p in products))

def process_purchase(telegram_id, product_id):
    user = db.get_user(telegram_id)
    if not user:
        return False, "❌ Usuário não encontrado. Use /start."
    if user["status"] == "banned":
        return False, "🚫 Conta suspensa."
    product = db.get_product(product_id)
    if not product:
        return False, "❌ Produto não encontrado."
    if product["estoque"] <= 0:
        return False, "❌ Produto esgotado."
    if user["saldo"] < product["preco"]:
        falta = product["preco"] - user["saldo"]
        return False, (f"💸 *Saldo insuficiente!*\n\n"
                       f"💰 Seu saldo: `{format_currency(user['saldo'])}`\n"
                       f"💳 Valor: `{format_currency(product['preco'])}`\n"
                       f"📉 Faltam: `{format_currency(falta)}`")
    if not db.decrement_estoque(product_id):
        return False, "❌ Produto esgotado."
    db.update_saldo(telegram_id, -product["preco"])
    pontos = max(1, int(product["preco"]))
    db.add_pontos(telegram_id, pontos)
    db.create_transaction(user_id=user["id"], valor=product["preco"], tipo="compra",
                          produto_id=product["id"], status="approved",
                          descricao=f"Compra: {product['nome']}")
    return True, (
        f"╔══════════════════════╗\n"
        f"  ✅ *COMPRA APROVADA!*\n"
        f"╚══════════════════════╝\n\n"
        f"🎉 *{product['nome']}*\n\n"
        f"📦 *Seus dados:*\n```\n{product.get('detalhes', 'N/D')}\n```\n\n"
        f"💰 *Debitado:* `{format_currency(product['preco'])}`\n"
        f"🏆 *Pontos ganhos:* `+{pontos} pts`\n\n"
        f"⚡ _Guarde seus dados com segurança!_"
    )

def add_product_service(nome, preco, tipo, nivel, pais, estoque, detalhes):
    if preco <= 0 or estoque < 0 or not nome.strip():
        return False, "Dados inválidos."
    pid = db.add_product(nome.strip(), round(preco,2), tipo.upper().strip(),
                         nivel.upper().strip(), pais.upper().strip(), estoque, detalhes.strip())
    return True, str(pid)

def remove_product_service(product_id):
    product = db.get_product(product_id)
    if not product:
        return False, "Produto não encontrado."
    db.delete_product(product_id)
    return True, product["nome"]

def search_products_service(query):
    query = query.strip()
    if len(query) < 2:
        return []
    return db.search_products(query)
