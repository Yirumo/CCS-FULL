import sqlite3
import logging
from typing import Optional
from config import DATABASE_PATH, STATUS_ACTIVE

logger = logging.getLogger(__name__)

def get_connection():
    conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_id INTEGER UNIQUE NOT NULL,
            username TEXT,
            full_name TEXT,
            saldo REAL DEFAULT 0.0,
            pontos INTEGER DEFAULT 0,
            referidos INTEGER DEFAULT 0,
            status TEXT DEFAULT 'active',
            referrer_id INTEGER,
            data_cadastro TEXT DEFAULT (datetime('now','localtime'))
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            preco REAL NOT NULL,
            tipo TEXT NOT NULL,
            nivel TEXT NOT NULL DEFAULT 'CLASSIC',
            pais TEXT NOT NULL DEFAULT 'BR',
            estoque INTEGER NOT NULL DEFAULT 0,
            detalhes TEXT,
            ativo INTEGER DEFAULT 1,
            data_criacao TEXT DEFAULT (datetime('now','localtime'))
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            produto_id INTEGER,
            valor REAL NOT NULL,
            tipo TEXT NOT NULL DEFAULT 'compra',
            status TEXT NOT NULL DEFAULT 'pending',
            payment_id TEXT,
            descricao TEXT,
            data TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (user_id) REFERENCES users(id),
            FOREIGN KEY (produto_id) REFERENCES products(id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS referrals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            afiliado_id INTEGER NOT NULL,
            indicado_id INTEGER NOT NULL,
            comissao REAL DEFAULT 0.0,
            paga INTEGER DEFAULT 0,
            data TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (afiliado_id) REFERENCES users(id),
            FOREIGN KEY (indicado_id) REFERENCES users(id)
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS manual_payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            valor REAL NOT NULL,
            file_id TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            data TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()
    logger.info("Banco inicializado.")

def get_user(telegram_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()
    conn.close()
    return row

def create_user(telegram_id, username, full_name, referrer_id=None):
    conn = get_connection()
    conn.execute("INSERT OR IGNORE INTO users (telegram_id, username, full_name, referrer_id) VALUES (?, ?, ?, ?)",
                 (telegram_id, username, full_name, referrer_id))
    conn.commit()
    conn.close()

def update_saldo(telegram_id, valor):
    conn = get_connection()
    conn.execute("UPDATE users SET saldo = saldo + ? WHERE telegram_id = ?", (valor, telegram_id))
    conn.commit()
    row = conn.execute("SELECT saldo FROM users WHERE telegram_id = ?", (telegram_id,)).fetchone()
    conn.close()
    return row["saldo"] if row else 0.0

def add_pontos(telegram_id, pontos):
    conn = get_connection()
    conn.execute("UPDATE users SET pontos = pontos + ? WHERE telegram_id = ?", (pontos, telegram_id))
    conn.commit()
    conn.close()

def ban_user(telegram_id):
    conn = get_connection()
    conn.execute("UPDATE users SET status = 'banned' WHERE telegram_id = ?", (telegram_id,))
    conn.commit()
    conn.close()

def unban_user(telegram_id):
    conn = get_connection()
    conn.execute("UPDATE users SET status = 'active' WHERE telegram_id = ?", (telegram_id,))
    conn.commit()
    conn.close()

def get_all_users():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM users").fetchall()
    conn.close()
    return rows

def count_users():
    conn = get_connection()
    row = conn.execute("SELECT COUNT(*) as total FROM users").fetchone()
    conn.close()
    return row["total"] if row else 0

def get_product(product_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM products WHERE id = ? AND ativo = 1", (product_id,)).fetchone()
    conn.close()
    return row

def get_products_by_tipo(tipo):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM products WHERE tipo = ? AND ativo = 1 AND estoque > 0 ORDER BY nivel, preco", (tipo,)).fetchall()
    conn.close()
    return rows

def get_products_by_nivel(tipo, nivel):
    conn = get_connection()
    rows = conn.execute("SELECT * FROM products WHERE tipo = ? AND nivel = ? AND ativo = 1 AND estoque > 0 ORDER BY preco", (tipo, nivel)).fetchall()
    conn.close()
    return rows

def get_all_products(only_active=True):
    conn = get_connection()
    if only_active:
        rows = conn.execute("SELECT * FROM products WHERE ativo = 1 ORDER BY tipo, nivel, preco").fetchall()
    else:
        rows = conn.execute("SELECT * FROM products ORDER BY tipo, nivel, preco").fetchall()
    conn.close()
    return rows

def add_product(nome, preco, tipo, nivel, pais, estoque, detalhes):
    conn = get_connection()
    cur = conn.execute("INSERT INTO products (nome, preco, tipo, nivel, pais, estoque, detalhes) VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (nome, preco, tipo, nivel, pais, estoque, detalhes))
    pid = cur.lastrowid
    conn.commit()
    conn.close()
    return pid

def delete_product(product_id):
    conn = get_connection()
    conn.execute("UPDATE products SET ativo = 0 WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    return True

def decrement_estoque(product_id):
    conn = get_connection()
    row = conn.execute("SELECT estoque FROM products WHERE id = ? AND ativo = 1", (product_id,)).fetchone()
    if not row or row["estoque"] <= 0:
        conn.close()
        return False
    conn.execute("UPDATE products SET estoque = estoque - 1 WHERE id = ?", (product_id,))
    conn.commit()
    conn.close()
    return True

def search_products(query):
    conn = get_connection()
    pattern = f"%{query}%"
    rows = conn.execute("SELECT * FROM products WHERE ativo = 1 AND estoque > 0 AND (nome LIKE ? OR tipo LIKE ? OR nivel LIKE ? OR pais LIKE ?) ORDER BY preco",
                        (pattern, pattern, pattern, pattern)).fetchall()
    conn.close()
    return rows

def create_transaction(user_id, valor, tipo="compra", produto_id=None, status="pending", payment_id=None, descricao=None):
    conn = get_connection()
    cur = conn.execute("INSERT INTO transactions (user_id, produto_id, valor, tipo, status, payment_id, descricao) VALUES (?, ?, ?, ?, ?, ?, ?)",
                       (user_id, produto_id, valor, tipo, status, payment_id, descricao))
    tid = cur.lastrowid
    conn.commit()
    conn.close()
    return tid

def update_transaction_status(payment_id, status):
    conn = get_connection()
    conn.execute("UPDATE transactions SET status = ? WHERE payment_id = ?", (status, payment_id))
    conn.commit()
    row = conn.execute("SELECT * FROM transactions WHERE payment_id = ?", (payment_id,)).fetchone()
    conn.close()
    return row

def get_transaction_by_payment_id(payment_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM transactions WHERE payment_id = ?", (payment_id,)).fetchone()
    conn.close()
    return row

def get_user_transactions(user_id, limit=10):
    conn = get_connection()
    rows = conn.execute("""SELECT t.*, p.nome as produto_nome FROM transactions t
                           LEFT JOIN products p ON t.produto_id = p.id
                           WHERE t.user_id = ? ORDER BY t.data DESC LIMIT ?""",
                        (user_id, limit)).fetchall()
    conn.close()
    return rows

def get_total_revenue():
    conn = get_connection()
    row = conn.execute("SELECT SUM(valor) as total FROM transactions WHERE status = 'approved'").fetchone()
    conn.close()
    return row["total"] if row and row["total"] else 0.0

def create_referral(afiliado_id, indicado_id):
    conn = get_connection()
    conn.execute("INSERT OR IGNORE INTO referrals (afiliado_id, indicado_id) VALUES (?, ?)", (afiliado_id, indicado_id))
    conn.execute("UPDATE users SET referidos = referidos + 1 WHERE id = ?", (afiliado_id,))
    conn.commit()
    conn.close()

def pay_referral_commission(indicado_telegram_id, deposit_valor, commission_percent):
    conn = get_connection()
    indicado_row = conn.execute("SELECT id FROM users WHERE telegram_id = ?", (indicado_telegram_id,)).fetchone()
    if not indicado_row:
        conn.close()
        return None
    ref_row = conn.execute("SELECT * FROM referrals WHERE indicado_id = ? AND paga = 0", (indicado_row["id"],)).fetchone()
    if not ref_row:
        conn.close()
        return None
    comissao = round(deposit_valor * (commission_percent / 100), 2)
    afiliado_row = conn.execute("SELECT telegram_id FROM users WHERE id = ?", (ref_row["afiliado_id"],)).fetchone()
    if afiliado_row:
        conn.execute("UPDATE users SET saldo = saldo + ? WHERE id = ?", (comissao, ref_row["afiliado_id"]))
        conn.execute("UPDATE referrals SET comissao = ?, paga = 1 WHERE id = ?", (comissao, ref_row["id"]))
        conn.commit()
    conn.close()
    return afiliado_row["telegram_id"] if afiliado_row else None

def get_referral_stats(user_id):
    conn = get_connection()
    row = conn.execute("SELECT COUNT(*) as total, SUM(comissao) as total_comissao FROM referrals WHERE afiliado_id = ?", (user_id,)).fetchone()
    conn.close()
    return {"total": row["total"] if row else 0, "total_comissao": row["total_comissao"] if row and row["total_comissao"] else 0.0}

def create_manual_payment(user_id, valor, file_id):
    conn = get_connection()
    cur = conn.execute("INSERT INTO manual_payments (user_id, valor, file_id) VALUES (?, ?, ?)", (user_id, valor, file_id))
    pid = cur.lastrowid
    conn.commit()
    conn.close()
    return pid

def get_pending_manual_payments():
    conn = get_connection()
    rows = conn.execute("""SELECT mp.*, u.telegram_id, u.username FROM manual_payments mp
                           JOIN users u ON mp.user_id = u.id
                           WHERE mp.status = 'pending' ORDER BY mp.data ASC""").fetchall()
    conn.close()
    return rows

def approve_manual_payment(payment_id):
    conn = get_connection()
    row = conn.execute("SELECT * FROM manual_payments WHERE id = ?", (payment_id,)).fetchone()
    if row and row["status"] == "pending":
        conn.execute("UPDATE manual_payments SET status = 'approved' WHERE id = ?", (payment_id,))
        conn.commit()
    conn.close()
    return row

def reject_manual_payment(payment_id):
    conn = get_connection()
    conn.execute("UPDATE manual_payments SET status = 'rejected' WHERE id = ?", (payment_id,))
    conn.commit()
    conn.close()
