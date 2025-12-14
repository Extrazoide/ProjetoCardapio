import sqlite3
from flask import g, current_app
import os
from datetime import datetime


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DB_PATH"],
            check_same_thread=False
        )
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db:
        db.close()


def init_db(app):
    app.teardown_appcontext(close_db)

    db_path = app.config["DB_PATH"]
    novo = not os.path.exists(db_path)

    conn = sqlite3.connect(db_path)
    c = conn.cursor()

    # =========================
    #  CATEGORIAS
    # =========================
    c.execute("""
        CREATE TABLE IF NOT EXISTS categorias (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT UNIQUE NOT NULL,
            cor TEXT,
            ordem INTEGER
        )
    """)

    # =========================
    #  PRODUTOS
    # =========================
    c.execute("""
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            preco REAL NOT NULL,
            descricao TEXT,
            imagem TEXT,
            categoria_id INTEGER,
            FOREIGN KEY(categoria_id) REFERENCES categorias(id)
        )
    """)

    # =========================
    #  PEDIDOS
    #  (já incluindo sessao_id)
    # =========================
    c.execute("""
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente TEXT,
            telefone TEXT,
            endereco TEXT,
            pagamento TEXT,
            observacao TEXT,
            total REAL,
            status TEXT DEFAULT 'novo',
            data_hora TEXT,
            sessao_id INTEGER
        )
    """)

    # Garante a coluna sessao_id se a tabela já existir antiga
    try:
        cols = c.execute("PRAGMA table_info(pedidos)").fetchall()
        colnames = [col[1] for col in cols]
        if "sessao_id" not in colnames:
            c.execute("ALTER TABLE pedidos ADD COLUMN sessao_id INTEGER")
    except Exception:
        # Se der erro, ignora (provavelmente já existe)
        pass

    # =========================
    #  ITENS DO PEDIDO
    # =========================
    c.execute("""
        CREATE TABLE IF NOT EXISTS pedido_itens (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER,
            produto TEXT,
            preco REAL,
            qtd INTEGER,
            subtotal REAL,
            FOREIGN KEY(pedido_id) REFERENCES pedidos(id)
        )
    """)

    # =========================
    #  MESAS
    # =========================
    c.execute("""
        CREATE TABLE IF NOT EXISTS mesas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            ativa INTEGER DEFAULT 1,
            ordem INTEGER,
            capacidade INTEGER,
            observacao TEXT
        )
    """)

    # Garantir colunas capacidade/observacao se a tabela já existia
    try:
        cols_m = c.execute("PRAGMA table_info(mesas)").fetchall()
        colnames_m = [col[1] for col in cols_m]
        if "capacidade" not in colnames_m:
            c.execute("ALTER TABLE mesas ADD COLUMN capacidade INTEGER")
        if "observacao" not in colnames_m:
            c.execute("ALTER TABLE mesas ADD COLUMN observacao TEXT")
    except Exception:
        pass

    # =========================
    #  SESSÕES DE MESAS
    # =========================
    c.execute("""
        CREATE TABLE IF NOT EXISTS mesas_sessoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            mesa_id INTEGER NOT NULL,
            aberta_em DATETIME DEFAULT CURRENT_TIMESTAMP,
            fechada_em DATETIME,
            atendente TEXT,
            FOREIGN KEY (mesa_id) REFERENCES mesas(id)
        )
    """)

    # =========================
    #  DADOS INICIAIS (primeira vez)
    # =========================
    if novo:
        categorias = ["Lanches", "Bebidas", "Porções"]
        for nome in categorias:
            c.execute("INSERT INTO categorias (nome) VALUES (?)", (nome,))

        produtos = [
            ("X-Salada", 16.00,
             "Pão, carne 90g, queijo, alface, tomate",
             "img/xsalada.png", 1),

            ("Coca-Cola Lata 350ml", 6.00,
             "Refrigerante gelado",
             "img/cocalata.png", 2),

            ("Batata Frita Média", 15.00,
             "Porção crocante",
             "img/batata.png", 3),
        ]

        c.executemany("""
            INSERT INTO produtos (nome, preco, descricao, imagem, categoria_id)
            VALUES (?, ?, ?, ?, ?)
        """, produtos)

    conn.commit()
    conn.close()
