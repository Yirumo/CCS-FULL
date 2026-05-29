import logging
from aiogram import Router, F
from aiogram.types import (Message, CallbackQuery, InlineQuery,
                            InlineQueryResultArticle, InputTextMessageContent, BufferedInputFile)
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import database as db
import keyboards as kb
from config import ADMIN_IDS, TX_APPROVED
from services.products import (get_available_tipos, get_available_niveis,
                                process_purchase, add_product_service,
                                remove_product_service, search_products_service)
from services.referrals import process_new_user, process_deposit_commission, build_referral_message
from services.payments import create_pix_payment
from utils.security import (anti_flood, anti_flood_callback, require_admin, check_banned,
                             validate_valor, validate_product_id, validate_telegram_id, sanitize_text)
from utils.helpers import (build_account_message, build_product_message,
                           build_stats_message, format_currency)
logger = logging.getLogger(__name__)
router = Router()
class DepositoStates(StatesGroup):
    aguardando_valor = State()
    aguardando_comprov = State()
    aguardando_valor_manual = State()
class AdminStates(StatesGroup):
    add_nome = State()
    add_preco = State()
    add_tipo = State()
    add_nivel = State()
    add_pais = State()
    add_estoque = State()
    add_detalhes = State()
    gerar_saldo_id = State()
    gerar_saldo_valor = State()
@router.message(CommandStart())
@anti_flood
@check_banned
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user = message.from_user
    args = message.text.split(maxsplit=1)
    ref_param = args[1].strip() if len(args) > 1 else None
    db.create_user(telegram_id=user.id, username=user.username or "", full_name=user.full_name or "")
    referrer_id = process_new_user(user.id, ref_param)
    if referrer_id:
        try:
            await message.bot.send_message(referrer_id, f"🎉 *Novo indicado!*\n👤 @{user.username or user.full_name} se cadastrou!", parse_mode="Markdown")
        except:
            pass
    await message.answer(f"╔══════════════════════╗\n  ⚡ *EQUIPERICA7STORE*\n╚══════════════════════╝\n\nBem-vindo, *{user.first_name}*! 🔥\n\nProdutos premium entregues na hora.\n\n👇 *Escolha:*", reply_markup=kb.kb_main_menu(), parse_mode="Markdown")
@router.callback_query(F.data == "menu_main")
@anti_flood_callback
async def cb_menu_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(f"╔══════════════════════╗\n  ⚡ *EQUIPERICA7STORE*\n╚══════════════════════╝\n\nOlá, *{callback.from_user.first_name}*! 🔥\n\n👇 *Escolha:*", reply_markup=kb.kb_main_menu(), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data == "menu_comprar")
@anti_flood_callback
async def cb_menu_comprar(callback: CallbackQuery):
    tipos = get_available_tipos()
    if not tipos:
        await callback.answer("❌ Nenhum produto disponível.", show_alert=True)
        return
    await callback.message.edit_text("🛒 *COMPRAR*\n\nEscolha a categoria:", reply_markup=kb.kb_categorias(tipos), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data.startswith("cat_"))
@anti_flood_callback
async def cb_categoria(callback: CallbackQuery):
    tipo = callback.data.split("_", 1)[1]
    niveis = get_available_niveis(tipo)
    if not niveis:
        await callback.answer("❌ Sem estoque.", show_alert=True)
        return
    await callback.message.edit_text(f"🏷️ *{tipo.upper()}*\n\nEscolha o nível:", reply_markup=kb.kb_niveis(tipo, niveis), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data.startswith("nivel_"))
@anti_flood_callback
async def cb_nivel(callback: CallbackQuery):
    parts = callback.data.split("_", 2)
    if len(parts) < 3:
        await callback.answer("Erro.", show_alert=True)
        return
    tipo, nivel = parts[1], parts[2]
    products = db.get_products_by_nivel(tipo, nivel)
    if not products:
        await callback.answer("❌ Sem estoque.", show_alert=True)
        return
    await callback.message.edit_text(f"💳 *{tipo.upper()} — {nivel}*\n\nEscolha:", reply_markup=kb.kb_produtos(products), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data.startswith("prod_"))
@anti_flood_callback
async def cb_produto(callback: CallbackQuery):
    ok, result = validate_product_id(callback.data.split("_", 1)[1])
    if not ok:
        await callback.answer("ID inválido.", show_alert=True)
        return
    product = db.get_product(result)
    if not product:
        await callback.answer("❌ Produto indisponível.", show_alert=True)
        return
    await callback.message.edit_text(build_product_message(dict(product)), reply_markup=kb.kb_confirmar_compra(result), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data.startswith("buy_"))
@anti_flood_callback
async def cb_comprar(callback: CallbackQuery):
    ok, result = validate_product_id(callback.data.split("_", 1)[1])
    if not ok:
        await callback.answer("ID inválido.", show_alert=True)
        return
    success, msg = process_purchase(callback.from_user.id, result)
    if success:
        await callback.message.answer(msg, parse_mode="Markdown")
        await callback.message.edit_text("✅ *Compra realizada!*\nVeja a mensagem acima.", reply_markup=kb.kb_voltar_menu(), parse_mode="Markdown")
    else:
        await callback.message.edit_text(msg, reply_markup=kb.kb_voltar_menu(), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data == "menu_conta")
@anti_flood_callback
async def cb_menu_conta(callback: CallbackQuery):
    user_db = db.get_user(callback.from_user.id)
    if not user_db:
        await callback.answer("Faça /start primeiro.", show_alert=True)
        return
    await callback.message.edit_text(build_account_message(dict(user_db)), reply_markup=kb.kb_conta(callback.from_user.id), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data == "conta_historico")
@anti_flood_callback
async def cb_historico(callback: CallbackQuery):
    user_db = db.get_user(callback.from_user.id)
    if not user_db:
        await callback.answer("Faça /start primeiro.", show_alert=True)
        return
    txs = db.get_user_transactions(user_db["id"], limit=5)
    if not txs:
        await callback.answer("Nenhuma transação.", show_alert=True)
        return
    lines = ["📊 *ÚLTIMAS TRANSAÇÕES*\n"]
    for tx in txs:
        icon = "✅" if tx["status"] == "approved" else "⏳"
        lines.append(f"{icon} `{tx['data'][:10]}` — *{tx['tipo'].upper()}* — `{format_currency(tx['valor'])}`")
    await callback.message.edit_text("\n".join(lines), reply_markup=kb.kb_voltar_menu(), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data == "menu_afiliados")
@anti_flood_callback
async def cb_afiliados(callback: CallbackQuery):
    await callback.message.edit_text(build_referral_message(callback.from_user.id), reply_markup=kb.kb_voltar_menu(), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data == "menu_deposito")
@anti_flood_callback
async def cb_menu_deposito(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("💳 *ADICIONAR SALDO*\n\nEscolha o método:", reply_markup=kb.kb_deposito(), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data == "dep_auto")
@anti_flood_callback
async def cb_dep_auto(callback: CallbackQuery):
    await callback.message.edit_text("⚡ *PIX AUTOMÁTICO*\n\nEscolha o valor:", reply_markup=kb.kb_valores_deposito(), parse_mode="Markdown")
    await callback.answer()
@router.callback_query(F.data.startswith("val_"))
@anti_flood_callback
async def cb_valor_selecionado(callback: CallbackQuery, state: FSMContext):
    val_str = callback.data.split("_", 1)[1]
    if val_str == "custom":
        await state.set_state(DepositoStates.aguardando_valor)
        await callback.message.edit_text("✏️ *Digite o valor:*\nEx: `50`", reply_markup=kb.kb_voltar_menu(), parse_mode="Markdown")
        await callback.answer()
        return
    ok, valor = validate_valor(val_str)
    if not ok:
        await callback.answer(f"❌ {valor}", show_alert=True)
        return
    await _gerar_pix(callback.message, callback.from_user.id, valor, state)
    await callback.answer()
@router.message(DepositoStates.aguardando_valor)
@anti_flood
async def msg_valor_deposito(message: Message, state: FSMContext):
    ok, result = validate_valor(message.text or "")
    if not ok:
        await message.answer(f"❌ {result}")
        return
    await _gerar_pix(message, message.from_user.id, result, state)
async def _gerar_pix(target, telegram_id, valor, state):
    user_db = db.get_user(telegram_id)
    if not user_db:
        await target.answer("Faça /start primeiro.")
        return
    aguarde = await target.answer(f"⏳ Gerando Pix de *{format_currency(valor)}*...", parse_mode="Markdown")
    success, data = await create_pix_payment(telegram_id, valor)
    if not success:
        await aguarde.edit_text(f"❌ *Erro:* _{data.get('error')}_", parse_mode="Markdown")
        return
    payment_id = data["payment_id"]
    qr_code = data["qr_code"]
    qr_base64 = data["qr_code_base64"]
    db.create_transaction(user_id=user_db["id"], valor=valor, tipo="deposito", status="pending", payment_id=payment_id, descricao=f"Deposito {format_currency(valor)}")
    await state.clear()
    await aguarde.edit_text(f"✅ *PIX GERADO!*\n\n💰 `{format_currency(valor)}`\n🆔 `{payment_id}`\n\n📋 *Código:*\n`{qr_code}`\n\n⏰ _Válido 30 min_", parse_mode="Markdown")
    if qr_base64:
        try:
import base64
            img = base64.b64decode(qr_base64)
            await target.answer_photo(BufferedInputFile(img, filename="qr.png"), caption="📱 *Escaneie o QR Code*", parse_mode="Markdown")
        except Exception as e:
            logger.warning(f"QR erro: {e}")
@router.callback_query(F.data == "dep_manual")
@anti_flood_callback
async def cb_dep_manual(callback: CallbackQuery, state: FSMContext):
    await state.set_state(DepositoStates.aguardando_valor_manual)
    await callback.message.edit_text("📷 *PIX MANUAL*\n\n1️⃣ Informe o *valor* pago:\nEx: `50`", reply_markup=kb.kb_voltar_menu(), parse_mode="Markdown")
    await callback.answer()
@router.message(DepositoStates.aguardando_valor_manual)
@anti_flood
async def msg_valor_manual(message: Message, state: FSMContext):
    ok, result = validate_valor(message.text or "")
    if not ok:
        await message.answer(f"❌ {result}")
        return
    await state.update_data(valor_manual=result)
    await state.set_state(DepositoStates.aguardando_comprov)
    await message.answer(f"✅ Valor: *{format_currency(result)}*\n\n2️⃣ Envie o *comprovante* (foto):", parse_mode="Markdown")
@router.message(DepositoStates.aguardando_comprov, F.photo)
@anti_flood
async def msg_comprovante(message: Message, state: FSMContext):
    data = await state.get_data()
    valor = data.get("valor_manual", 0.0)
    user_db = db.get_user(message.from_user.id)
    if not user_db:
        await state.clear()
        await message.answer("Faça /start primeiro.")
        return
    file_id = message.photo[-1].file_id
    payment_id = db.create_manual_payment(user_db["id"], valor, file_id)
    await state.clear()
    await message.answer(f"📤 *Enviado!*\n\n💰 `{format_currency(valor)}`\n🆔 `#{payment_id}`\n\n⏳ _Aprovação em até 30 min._", parse_mode="Markdown")
    for admin_id in ADMIN_IDS:
        try:
            await message.bot.send_photo(admin_id, file_id, caption=(f"📷 *#{payment_id}*\n👤 @{message.from_user.username or 'N/D'} (`{message.from_user.id}`)\n💰 `{format_currency(valor)}`"), parse_mode="Markdown", reply_markup=kb.kb_admin_manual_payment(payment_id, message.from_user.id))
        except Exception as e:
            logger.warning(f"Erro admin {admin_id}: {e}")
@router.message(DepositoStates.aguardando_comprov)
async def msg_comprov_invalido(message: Message):
    await message.answer("❌ Envie uma *foto*.", parse_mode="Markdown")
@router.callback_query(F.data.startswith("adm_ap_"))
async def cb_admin_aprovar(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("🚫 Sem permissão.", show_alert=True)
        return
    parts = callback.data.split("_")
    payment_id, user_telegram_id = int(parts[2]), int(parts[3])
    row = db.approve_manual_payment(payment_id)
    if not row or row["status"] != "approved":
        await callback.answer("❌ Já processado.", show_alert=True)
        return
    valor = row["valor"]
    novo_saldo = db.update_saldo(user_telegram_id, valor)
    afiliado_id = process_deposit_commission(user_telegram_id, valor)
    if afiliado_id:
        try:
            await callback.bot.send_message(afiliado_id, "💰 *Comissão recebida!* 🎉", parse_mode="Markdown")
        except:
            pass
    try:
        await callback.bot.send_message(user_telegram_id, f"✅ *Aprovado!*\n\n💰 `{format_currency(valor)}`\n💳 Saldo: `{format_currency(novo_saldo)}`\n\nBoas compras! 🔥", parse_mode="Markdown")
    except:
        pass
    await callback.message.edit_caption(callback.message.caption + f"\n\n✅ *APROVADO*", parse_mode="Markdown")
    await callback.answer("✅ Aprovado!")
@router.callback_query(F.data.startswith("adm_rj_"))
async def cb_admin_rejeitar(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("🚫 Sem permissão.", show_alert=True)
        return
    parts = callback.data.split("_")
    payment_id, user_telegram_id = int(parts[2]), int(parts[3])
    db.reject_manual_payment(payment_id)
    try:
        await callback.bot.send_message(user_telegram_id, f"❌ *Rejeitado!*\nProtocolo: `#{payment_id}`", parse_mode="Markdown")
    except:
        pass
    await callback.message.edit_caption(callback.message.caption + f"\n\n❌ *REJEITADO*", parse_mode="Markdown")
    await callback.answer("❌ Rejeitado.")
@router.inline_query()
async def inline_search(inline_query: InlineQuery):
    query = inline_query.query.strip()
    results = []
    if len(query) >= 2:
        products = search_products_service(query)
        for p in products[:20]:
            results.append(InlineQueryResultArticle(id=str(p["id"]), title=f"💳 {p['nome']} — {format_currency(p['preco'])}", description=f"{p['tipo'].upper()} | {p['nivel']} | {p['pais']}", input_message_content=InputTextMessageContent(message_text=f"⚡ *{p['nome']}*\n\n💰 `{format_currency(p['preco'])}`\n🏷️ `{p['tipo'].upper()}` | 🎖️ `{p['nivel']}` | 🌍 `{p['pais']}`\n\n👉 Abra o bot!", parse_mode="Markdown")))
    if not results:
        results.append(InlineQueryResultArticle(id="noresult", title="🔍 Nenhum produto encontrado", description=f"'{query}'", input_message_content=InputTextMessageContent(message_text="❌ Nenhum produto encontrado.")))
    await inline_query.answer(results, cache_time=30, is_personal=True)
@router.message(Command("stats"))
@require_admin
async def cmd_stats(message: Message):
    await message.answer(build_stats_message(db.count_users(), db.get_total_revenue(), len(db.get_all_products(only_active=True))), parse_mode="Markdown")
@router.message(Command("add_product"))
@require_admin
async def cmd_add_product(message: Message, state: FSMContext):
    await state.set_state(AdminStates.add_nome)
    await message.answer("➕ *ADICIONAR PRODUTO*\n\nPasso 1/7 — *Nome:*", parse_mode="Markdown")
@router.message(AdminStates.add_nome)
async def adm_add_nome(message: Message, state: FSMContext):
    await state.update_data(nome=sanitize_text(message.text, 100))
    await state.set_state(AdminStates.add_preco)
    await message.answer("Passo 2/7 — *Preço* (ex: 49.90):", parse_mode="Markdown")
@router.message(AdminStates.add_preco)
async def adm_add_preco(message: Message, state: FSMContext):
    ok, result = validate_valor(message.text or "")
    if not ok:
        await message.answer(f"❌ {result}")
        return
    await state.update_data(preco=result)
    await state.set_state(AdminStates.add_tipo)
    await message.answer("Passo 3/7 — *Tipo* (ex: BIN, CC):", parse_mode="Markdown")
@router.message(AdminStates.add_tipo)
async def adm_add_tipo(message: Message, state: FSMContext):
    await state.update_data(tipo=sanitize_text(message.text, 30).upper())
    await state.set_state(AdminStates.add_nivel)
    await message.answer("Passo 4/7 — *Nível* (ex: CLASSIC, GOLD):", parse_mode="Markdown")
@router.message(AdminStates.add_nivel)
async def adm_add_nivel(message: Message, state: FSMContext):
    await state.update_data(nivel=sanitize_text(message.text, 30).upper())
    await state.set_state(AdminStates.add_pais)
    await message.answer("Passo 5/7 — *País* (ex: BR, US):", parse_mode="Markdown")
@router.message(AdminStates.add_pais)
async def adm_add_pais(message: Message, state: FSMContext):
    await state.update_data(pais=sanitize_text(message.text, 10).upper())
    await state.set_state(AdminStates.add_estoque)
    await message.answer("Passo 6/7 — *Estoque*:", parse_mode="Markdown")
@router.message(AdminStates.add_estoque)
async def adm_add_estoque(message: Message, state: FSMContext):
    try:
        estoque = int(message.text.strip())
        if estoque < 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Número inteiro positivo:")
        return
    await state.update_data(estoque=estoque)
    await state.set_state(AdminStates.add_detalhes)
    await message.answer("Passo 7/7 — *Dados do produto* _(entregue ao comprador)_:", parse_mode="Markdown")
@router.message(AdminStates.add_detalhes)
async def adm_add_detalhes(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.clear()
    ok, result = add_product_service(data["nome"], data["preco"], data["tipo"], data["nivel"], data["pais"], data["estoque"], sanitize_text(message.text, 2000))
    if ok:
        await message.answer(f"✅ *Produto adicionado!*\n🆔 `{result}`\n📦 *{data['nome']}*", parse_mode="Markdown")
    else:
        await message.answer(f"❌ {result}")
@router.message(Command("del_product"))
@require_admin
async def cmd_del_product(message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Uso: `/del_product <id>`", parse_mode="Markdown")
        return
    ok, result = validate_product_id(args[1])
    if not ok:
        await message.answer(f"❌ {result}")
        return
    success, name = remove_product_service(result)
    await message.answer(f"✅ *{name}* removido." if success else f"❌ {name}", parse_mode="Markdown")
@router.message(Command("gerar_saldo"))
@require_admin
async def cmd_gerar_saldo(message: Message, state: FSMContext):
    await state.set_state(AdminStates.gerar_saldo_id)
    await message.answer("💰 Informe o *Telegram ID*:", parse_mode="Markdown")
@router.message(AdminStates.gerar_saldo_id)
async def adm_gerar_saldo_id(message: Message, state: FSMContext):
    ok, tid = validate_telegram_id(message.text or "")
    if not ok:
        await message.answer(f"❌ {tid}")
        return
    user = db.get_user(tid)
    if not user:
        await message.answer(f"❌ Usuário `{tid}` não encontrado.", parse_mode="Markdown")
        return
    await state.update_data(target_id=tid)
    await state.set_state(AdminStates.gerar_saldo_valor)
    await message.answer(f"👤 *{user['full_name'] or tid}*\n\nInforme o *valor*:", parse_mode="Markdown")
@router.message(AdminStates.gerar_saldo_valor)
async def adm_gerar_saldo_valor(message: Message, state: FSMContext):
    ok, valor = validate_valor(message.text or "")
    if not ok:
        await message.answer(f"❌ {valor}")
        return
    data = await state.get_data()
    target_id = data["target_id"]
    await state.clear()
    novo_saldo = db.update_saldo(target_id, valor)
    db.create_transaction(user_id=db.get_user(target_id)["id"], valor=valor, tipo="credito_admin", status="approved", descricao=f"Admin {message.from_user.id}")
    await message.answer(f"✅ `{format_currency(valor)}` creditado!\n💳 Saldo: `{format_currency(novo_saldo)}`", parse_mode="Markdown")
    try:
        await message.bot.send_message(target_id, f"💰 *Saldo adicionado!*\n✅ `{format_currency(valor)}`\n💳 `{format_currency(novo_saldo)}`", parse_mode="Markdown")
    except:
        pass
@router.message(Command("ban"))
@require_admin
async def cmd_ban(message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Uso: `/ban <id>`", parse_mode="Markdown")
        return
    ok, tid = validate_telegram_id(args[1])
    if not ok:
        await message.answer(f"❌ {tid}")
        return
    if tid in ADMIN_IDS:
        await message.answer("🚫 Não é possível banir admin.")
        return
    db.ban_user(tid)
    await message.answer(f"🔨 `{tid}` banido.", parse_mode="Markdown")
    try:
        await message.bot.send_message(tid, "🚫 *Conta suspensa.*", parse_mode="Markdown")
    except:
        pass
@router.message(Command("unban"))
@require_admin
async def cmd_unban(message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Uso: `/unban <id>`", parse_mode="Markdown")
        return
    ok, tid = validate_telegram_id(args[1])
    if not ok:
        await message.answer(f"❌ {tid}")
        return
    db.unban_user(tid)
    await message.answer(f"✅ `{tid}` desbanido.", parse_mode="Markdown")
@router.message(Command("comprovantes"))
@require_admin
async def cmd_comprovantes(message: Message):
    payments = db.get_pending_manual_payments()
    if not payments:
        await message.answer("✅ Nenhum pendente.")
        return
    for p in payments:
        try:
            await message.bot.send_photo(message.chat.id, p["file_id"], caption=(f"📷 *#{p['id']}*\n👤 (`{p['telegram_id']}`)\n💰 `{format_currency(p['valor'])}`"), parse_mode="Markdown", reply_markup=kb.kb_admin_manual_payment(p["id"], p["telegram_id"]))
        except Exception as e:
            logger.error(f"Erro: {e}")
@router.message(Command("help"))
@require_admin
async def cmd_help_admin(message: Message):
    await message.answer("📋 *COMANDOS ADMIN*\n\n`/add_product`\n`/del_product <id>`\n`/gerar_saldo`\n`/ban <id>`\n`/unban <id>`\n`/stats`\n`/comprovantes`", parse_mode="Markdown")
@router.message()
@anti_flood
@check_banned
async def fallback_handler(message: Message, state: FSMContext):
    if await state.get_state():
        return
    await message.answer("👋 Use o menu:", reply_markup=kb.kb_main_menu(), parse_mode="Markdown")
ENDOFFILE
echo "handlers.py OK"
