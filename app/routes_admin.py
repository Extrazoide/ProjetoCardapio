from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify, current_app
from .db import get_db
from werkzeug.utils import secure_filename
from urllib.parse import quote
from datetime import datetime
import webbrowser
import os

bp_admin = Blueprint("admin", __name__)

# ============================================================
#  SISTEMA E PERMISSÕES
# ============================================================

def admin_required():
    """
    Somente ADMIN.
    - Se não estiver logado → /login
    - Se for atendente → manda para painel do atendente
    """
    if "user_id" not in session:
        return redirect("/login")

    role = session.get("role")
    if role != "admin":
        return redirect("/painel/atendente")

    return None


def atendente_required():
    """
    Admin OU Atendente.
    - Se não estiver logado → /login
    """
    if "user_id" not in session:
        return redirect("/login")

    role = session.get("role")
    if role not in ("admin", "atendente"):
        return redirect("/login")

    return None
@bp_admin.route("/admin/usuario/novo", methods=["POST"])
def admin_usuario_novo():
    block = admin_required()
    if block:
        return block

    nome = request.form["nome"].strip()
    username = request.form["username"].strip()
    senha = request.form["senha"]
    role = request.form["role"]

    from werkzeug.security import generate_password_hash
    senha_hash = generate_password_hash(senha)

    db = get_db()

    try:
        db.execute("""
            INSERT INTO usuarios (nome, username, senha_hash, role)
            VALUES (?, ?, ?, ?)
        """, (nome, username, senha_hash, role))
        db.commit()
    except Exception as e:
        return f"Erro ao cadastrar usuário: {e}"

    return redirect(url_for("admin.admin_usuarios"))
@bp_admin.route("/admin/usuarios")
def admin_usuarios():
    block = admin_required()
    if block:
        return block

    db = get_db()
    usuarios = db.execute("""
        SELECT id, nome, username, role
        FROM usuarios
        ORDER BY id DESC
    """).fetchall()

    return render_template("painel_usuarios.html", usuarios=usuarios)


# ============================================================
#  PAINEL ADMIN
# ============================================================

@bp_admin.route("/painel")
def painel_admin():
    block = admin_required()
    if block:
        return block
    return render_template("painel_admin.html")


# ============================================================
#  PAINEL ATENDENTE
# ============================================================

@bp_admin.route("/painel/atendente")
def painel_atendente():
    block = atendente_required()
    if block:
        return block
    return render_template("painel_atendente.html")


# ============================================================
#  PAINEL DA COZINHA
# ============================================================

@bp_admin.route("/cozinha")
def cozinha():
    # admin ou atendente
    block = atendente_required()
    if block:
        return block

    return render_template("cozinha.html")


# ============================================================
#  MESAS - LISTAGEM / CADASTRO / EDIÇÃO
# ============================================================

@bp_admin.route("/admin/mesas")
def admin_mesas():
    block = admin_required()
    if block:
        return block

    db = get_db()
    mesas = db.execute("""
        SELECT id, nome, ativa, ordem, capacidade, observacao
        FROM mesas
        ORDER BY 
            CASE WHEN ordem IS NULL THEN 1 ELSE 0 END,
            ordem, nome
    """).fetchall()

    return render_template("admin_mesas.html", mesas=mesas)


@bp_admin.route("/admin/mesa/novo", methods=["POST"])
def admin_mesa_novo():
    block = admin_required()
    if block:
        return block

    db = get_db()
    nome = request.form["nome"]
    capacidade = request.form.get("capacidade") or None
    observacao = request.form.get("observacao") or None

    row = db.execute("SELECT MAX(ordem) FROM mesas").fetchone()
    prox_ordem = (row[0] or 0) + 1

    db.execute("""
        INSERT INTO mesas (nome, ativa, ordem, capacidade, observacao)
        VALUES (?, 1, ?, ?, ?)
    """, (nome, prox_ordem, capacidade, observacao))
    db.commit()

    return redirect(url_for("admin.admin_mesas"))


@bp_admin.route("/admin/mesa/<int:mesa_id>/atualizar", methods=["POST"])
def admin_mesa_atualizar(mesa_id):
    block = admin_required()
    if block:
        return block

    db = get_db()
    nome = request.form["nome"]
    capacidade = request.form.get("capacidade") or None
    observacao = request.form.get("observacao") or None
    ativa = 1 if request.form.get("ativa") == "on" else 0

    db.execute("""
        UPDATE mesas
        SET nome=?, capacidade=?, observacao=?, ativa=?
        WHERE id=?
    """, (nome, capacidade, observacao, ativa, mesa_id))
    db.commit()

    return redirect(url_for("admin.admin_mesas"))


@bp_admin.route("/admin/mesa/<int:mesa_id>/desativar")
def admin_mesa_desativar(mesa_id):
    block = admin_required()
    if block:
        return block

    db = get_db()
    db.execute("UPDATE mesas SET ativa=0 WHERE id=?", (mesa_id,))
    db.commit()
    return redirect(url_for("admin.admin_mesas"))


@bp_admin.route("/admin/mesa/<int:mesa_id>/ativar")
def admin_mesa_ativar(mesa_id):
    block = admin_required()
    if block:
        return block

    db = get_db()
    db.execute("UPDATE mesas SET ativa=1 WHERE id=?", (mesa_id,))
    db.commit()
    return redirect(url_for("admin.admin_mesas"))


# ============================================================
#  PAINEL DE MESAS — ATENDENTE E ADMIN
# ============================================================

@bp_admin.route("/admin/mesas/painel")
def painel_mesas():
    block = atendente_required()
    if block:
        return block

    db = get_db()
    mesas = db.execute("""
        SELECT 
            m.id, m.nome, m.capacidade, m.observacao, m.ativa, m.ordem,
            s.id AS sessao_id, s.aberta_em, s.fechada_em, s.atendente
        FROM mesas m
        LEFT JOIN mesas_sessoes s
            ON m.id = s.mesa_id
           AND s.fechada_em IS NULL
        WHERE m.ativa = 1
        ORDER BY 
            CASE WHEN m.ordem IS NULL THEN 1 ELSE 0 END,
            m.ordem, m.nome
    """).fetchall()

    return render_template("painel_mesas.html", mesas=mesas)


# ============================================================
#  ABRIR SESSÃO DA MESA
# ============================================================

@bp_admin.route("/admin/mesa/<int:mesa_id>/abrir")
def abrir_sessao_mesa(mesa_id):
    block = atendente_required()
    if block:
        return block

    db = get_db()

    sessao = db.execute("""
        SELECT id FROM mesas_sessoes 
        WHERE mesa_id=? AND fechada_em IS NULL
    """, (mesa_id,)).fetchone()

    if sessao:
        return redirect(f"/mesa/{mesa_id}")

    db.execute("""
        INSERT INTO mesas_sessoes (mesa_id, aberta_em)
        VALUES (?, CURRENT_TIMESTAMP)
    """, (mesa_id,))
    db.commit()

    return redirect(f"/mesa/{mesa_id}")


# ============================================================
#  PRODUTOS
# ============================================================

@bp_admin.route("/admin/produtos")
def admin_produtos():
    block = admin_required()
    if block:
        return block

    db = get_db()
    produtos = db.execute("""
        SELECT p.id, p.nome, p.descricao, p.preco, p.imagem,
               c.nome AS categoria
        FROM produtos p
        LEFT JOIN categorias c ON c.id = p.categoria_id
        ORDER BY p.id DESC
    """).fetchall()

    categorias = db.execute("SELECT id, nome FROM categorias").fetchall()

    return render_template("painel_produtos.html",
                           produtos=produtos,
                           categorias=categorias)


@bp_admin.route("/admin/produto/novo", methods=["POST"])
def admin_produto_novo():
    block = admin_required()
    if block:
        return block

    nome = request.form["nome"]
    preco = request.form["preco"]
    descricao = request.form["descricao"]
    categoria = request.form["categoria"]

    img_file = request.files.get("imagem")
    imagem_path = None

    if img_file and img_file.filename:
        nome_seguro = secure_filename(img_file.filename)
        destino = os.path.join(current_app.root_path, "static/img", nome_seguro)
        img_file.save(destino)
        imagem_path = f"img/{nome_seguro}"

    db = get_db()
    db.execute("""
        INSERT INTO produtos (nome, preco, descricao, imagem, categoria_id)
        VALUES (?, ?, ?, ?, ?)
    """, (nome, preco, descricao, imagem_path, categoria))
    db.commit()

    return redirect(url_for("admin.admin_produtos"))


@bp_admin.route("/admin/produto/<int:id>/excluir")
def admin_produto_excluir(id):
    block = admin_required()
    if block:
        return block

    db = get_db()
    produto = db.execute("SELECT imagem FROM produtos WHERE id=?", (id,)).fetchone()

    if produto and produto["imagem"]:
        caminho = os.path.join(current_app.root_path, "static", produto["imagem"])
        if os.path.exists(caminho):
            os.remove(caminho)

    db.execute("DELETE FROM produtos WHERE id=?", (id,))
    db.commit()

    return redirect(url_for("admin.admin_produtos"))


@bp_admin.route("/admin/produto/<int:id>/editar")
def admin_produto_editar(id):
    block = admin_required()
    if block:
        return block

    db = get_db()
    produto = db.execute("SELECT * FROM produtos WHERE id=?", (id,)).fetchone()
    categorias = db.execute("SELECT id, nome FROM categorias").fetchall()

    if not produto:
        return "Produto não encontrado", 404

    return render_template("editar_produto.html",
                           produto=produto,
                           categorias=categorias)


@bp_admin.route("/admin/produto/<int:id>/atualizar", methods=["POST"])
def admin_produto_atualizar(id):
    block = admin_required()
    if block:
        return block

    db = get_db()

    nome = request.form["nome"]
    preco = request.form["preco"]
    descricao = request.form["descricao"]
    categoria = request.form["categoria"]

    atual = db.execute("SELECT imagem FROM produtos WHERE id=?", (id,)).fetchone()
    imagem_atual = atual["imagem"]

    img_file = request.files.get("imagem")
    nova_imagem = imagem_atual

    if img_file and img_file.filename:
        nome_seguro = secure_filename(img_file.filename)
        destino = os.path.join(current_app.root_path, "static/img", nome_seguro)
        img_file.save(destino)
        nova_imagem = f"img/{nome_seguro}"

    db.execute("""
        UPDATE produtos
        SET nome=?, preco=?, descricao=?, categoria_id=?, imagem=?
        WHERE id=?
    """, (nome, preco, descricao, categoria, nova_imagem, id))
    db.commit()

    return redirect(url_for("admin.admin_produtos"))


# ============================================================
#  API — Painel cozinha
# ============================================================

@bp_admin.route("/api/pedidos")
def api_pedidos():
    db = get_db()
    pedidos = db.execute("""
        SELECT id, cliente, telefone, endereco, pagamento, observacao,
               total, status, data_hora, sessao_id
        FROM pedidos
        ORDER BY id DESC
    """).fetchall()

    itens_rows = db.execute("""
        SELECT pedido_id, produto, preco, qtd, subtotal
        FROM pedido_itens
    """).fetchall()

    itens_por_pedido = {}
    for i in itens_rows:
        itens_por_pedido.setdefault(i["pedido_id"], []).append({
            "produto": i["produto"],
            "preco": i["preco"],
            "qtd": i["qtd"],
            "subtotal": i["subtotal"],
        })

    lista = []

    for p in pedidos:
        if p["sessao_id"]:
            mesa_row = db.execute("""
                SELECT mesa_id FROM mesas_sessoes WHERE id=?
            """, (p["sessao_id"],)).fetchone()

            cliente = f"Mesa {mesa_row['mesa_id']}" if mesa_row else "Mesa ?"
            telefone = ""
            endereco = ""
        else:
            cliente = p["cliente"]
            telefone = p["telefone"]
            endereco = p["endereco"]

        lista.append({
            "id": p["id"],
            "cliente": cliente,
            "telefone": telefone,
            "endereco": endereco,
            "pagamento": p["pagamento"],
            "observacao": p["observacao"],
            "total": p["total"],
            "status": p["status"],
            "data_hora": p["data_hora"],
            "itens": itens_por_pedido.get(p["id"], [])
        })

    return jsonify(lista)


# ============================================================
#  ALTERAR STATUS DO PEDIDO
# ============================================================

@bp_admin.route("/api/pedido/<int:pedido_id>/status", methods=["POST"])
def api_pedido_status(pedido_id):
    db = get_db()
    dados = request.get_json() or {}
    novo_status = dados.get("status", "").strip().lower()

    pedido = db.execute("SELECT telefone FROM pedidos WHERE id=?", (pedido_id,)).fetchone()
    if not pedido:
        return jsonify({"ok": False, "erro": "Pedido não encontrado"}), 404

    telefone = pedido["telefone"]

    db.execute("UPDATE pedidos SET status=? WHERE id=?", (novo_status, pedido_id))
    db.commit()

    # msg_map = {
    #     "em preparo": "Olá! Seu pedido está sendo preparado com carinho 🍔🔥",
    #     "saiu para entrega": "Seu pedido saiu para entrega! 🚚💨",
    # }

    # if novo_status in msg_map:
    #     enviar_whatsapp(telefone, msg_map[novo_status])

    return jsonify({"ok": True})


# ============================================================
#  WHATSAPP — Suporte
# ============================================================

def enviar_whatsapp(telefone, mensagem):
    if not telefone:
        return

    numero = (
        telefone.replace(" ", "")
                .replace("(", "")
                .replace(")", "")
                .replace("-", "")
    )

    url = f"https://wa.me/55{numero}?text={quote(mensagem)}"

    try:
        webbrowser.open(url)
    except:
        print("Erro ao abrir WhatsApp")


# ============================================================
#  CATEGORIAS
# ============================================================

@bp_admin.route("/admin/categorias")
def admin_categorias():
    block = admin_required()
    if block:
        return block

    db = get_db()
    categorias = db.execute("SELECT * FROM categorias ORDER BY id ASC").fetchall()
    return render_template("painel_categorias.html", categorias=categorias)


@bp_admin.route("/admin/categoria/novo", methods=["POST"])
def admin_categoria_novo():
    block = admin_required()
    if block:
        return block

    nome = request.form["nome"]
    cor = request.form["cor"]

    db = get_db()
    db.execute("INSERT INTO categorias (nome, cor) VALUES (?, ?)", (nome, cor))
    db.commit()

    return redirect(url_for("admin.admin_categorias"))


@bp_admin.route("/admin/categoria/<int:id>/editar")
def admin_categoria_editar(id):
    block = admin_required()
    if block:
        return block

    db = get_db()
    categoria = db.execute("SELECT * FROM categorias WHERE id=?", (id,)).fetchone()
    if not categoria:
        return "Categoria não encontrada", 404
    return render_template("editar_categoria.html", categoria=categoria)


@bp_admin.route("/admin/categoria/<int:id>/atualizar", methods=["POST"])
def admin_categoria_atualizar(id):
    block = admin_required()
    if block:
        return block

    nome = request.form["nome"]
    cor = request.form["cor"]

    db = get_db()
    db.execute("""
        UPDATE categorias SET nome=?, cor=? WHERE id=?
    """, (nome, cor, id))
    db.commit()

    return redirect(url_for("admin.admin_categorias"))


@bp_admin.route("/admin/categoria/<int:id>/excluir")
def admin_categoria_excluir(id):
    block = admin_required()
    if block:
        return block

    db = get_db()

    produtos_usando = db.execute("""
        SELECT COUNT(*) FROM produtos WHERE categoria_id=?
    """, (id,)).fetchone()[0]

    if produtos_usando > 0:
        return "Não é possível excluir categoria com produtos vinculados.", 400

    db.execute("DELETE FROM categorias WHERE id=?", (id,))
    db.commit()

    return redirect(url_for("admin.admin_categorias"))


# ============================================================
#  ORDENAR CATEGORIAS
# ============================================================

@bp_admin.route("/admin/categorias/ordenar")
def admin_categorias_ordenar():
    block = admin_required()
    if block:
        return block

    db = get_db()
    categorias = db.execute("""
        SELECT id, nome, cor, ordem
        FROM categorias
        ORDER BY ordem ASC
    """).fetchall()

    return render_template("ordenar_categorias.html", categorias=categorias)


@bp_admin.route("/admin/categorias/ordenar/salvar", methods=["POST"])
def admin_categorias_ordenar_salvar():
    block = admin_required()
    if block:
        return block

    db = get_db()
    dados = request.get_json()
    nova_ordem = dados.get("ordem", [])

    for idx, cat_id in enumerate(nova_ordem):
        db.execute("UPDATE categorias SET ordem=? WHERE id=?", (idx, cat_id))

    db.commit()
    return jsonify({"ok": True})


# ============================================================
#  DASHBOARD + APIs
# ============================================================

@bp_admin.route("/admin/dashboard")
def dashboard():
    block = admin_required()
    if block:
        return block

    return render_template("dashboard.html")


@bp_admin.route("/api/stats/faturamento")
def stats_faturamento():
    db = get_db()

    hoje = datetime.now().strftime("%Y-%m-%d")

    fat_hoje = db.execute("""
        SELECT COALESCE(SUM(total),0)
        FROM pedidos
        WHERE DATE(data_hora) = ?
    """, (hoje,)).fetchone()[0]

    fat_mes = db.execute("""
        SELECT COALESCE(SUM(total),0)
        FROM pedidos
        WHERE strftime('%Y-%m', data_hora) = strftime('%Y-%m','now')
    """).fetchone()[0]

    total_pedidos = db.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]

    ticket_medio = 0
    if total_pedidos:
        soma = db.execute("SELECT SUM(total) FROM pedidos").fetchone()[0]
        ticket_medio = soma / total_pedidos

    return jsonify({
        "faturamento_hoje": fat_hoje,
        "faturamento_mes": fat_mes,
        "total_pedidos": total_pedidos,
        "ticket_medio": ticket_medio
    })


@bp_admin.route("/api/stats/horarios")
def stats_horarios():
    db = get_db()
    rows = db.execute("""
        SELECT strftime('%H', data_hora) AS hora, COUNT(*)
        FROM pedidos
        GROUP BY hora
        ORDER BY hora
    """).fetchall()

    return jsonify({
        "horas": [r["hora"] for r in rows],
        "quantidades": [r[1] for r in rows]
    })


@bp_admin.route("/api/stats/produtos")
def stats_produtos():
    db = get_db()
    rows = db.execute("""
        SELECT produto, SUM(qtd) as total
        FROM pedido_itens
        GROUP BY produto
        ORDER BY total DESC
        LIMIT 10
    """).fetchall()

    return jsonify({
        "produtos": [r["produto"] for r in rows],
        "quantidades": [r["total"] for r in rows]
    })


@bp_admin.route("/api/stats/categorias")
def stats_categorias():
    db = get_db()
    rows = db.execute("""
        SELECT c.nome, SUM(i.qtd)
        FROM pedido_itens i
        JOIN produtos p ON p.nome = i.produto
        JOIN categorias c ON c.id = p.categoria_id
        GROUP BY c.nome
    """).fetchall()

    return jsonify({
        "categorias": [r[0] for r in rows],
        "total": [r[1] for r in rows]
    })


@bp_admin.route("/api/stats/ultimos")
def stats_ultimos():
    db = get_db()
    rows = db.execute("""
        SELECT id, cliente, total
        FROM pedidos
        ORDER BY id DESC
        LIMIT 10
    """).fetchall()

    return jsonify([
        {"id": r["id"], "cliente": r["cliente"], "total": r["total"]}
        for r in rows
    ])
