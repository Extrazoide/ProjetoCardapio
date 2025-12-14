import sqlite3

DB = "banco.db"

print("\n🔍 Conectando ao banco:", DB)

try:
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    print("\n📌 Tabelas encontradas:")
    tabelas = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")]
    print(tabelas)

    print("\n📌 Primeiros pedidos (LIMIT 10):")
    pedidos = list(c.execute("SELECT * FROM pedidos LIMIT 10"))
    for p in pedidos:
        print(p)

    print("\n📌 Primeiros itens de pedidos (LIMIT 10):")
    itens = list(c.execute("SELECT * FROM pedido_itens LIMIT 10"))
    for i in itens:
        print(i)

    conn.close()
    print("\n✅ Finalizado com sucesso!")

except Exception as e:
    print("\n❌ ERRO ao acessar o banco:")
    print(e)
