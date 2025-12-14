from flask import Blueprint, render_template, request, jsonify, redirect
from .db import get_db
from datetime import datetime

# ==============================
# CONFIGURAÇÃO DE IMPRESSÃO
# ==============================

# Impressora ELGIN i9 (rede)
PRINTER_IP = "192.168.1.249"

# Ativa/desativa impressão
IMPRIMIR_COZINHA = False       # imprime pedido assim que é enviado
IMPRIMIR_FECHAMENTO = False    # imprime cupom ao fechar mesa

bp_public = Blueprint("public", __name__)
@bp_public.route("/mesa/<int:mesa_id>/fechar")
def mesa_fechar(mesa_id):
    db = get_db()

    mesa = db.execute("SELECT * FROM mesas WHERE id = ?", (mesa_id,)).fetchone()
    if not mesa:
        return "Mesa não encontrada", 404

    sessao = db.execute("""
        SELECT * FROM mesas_sessoes
        WHERE mesa_id = ? AND fechada_em IS NULL
    """, (mesa_id,)).fetchone()
    if not sessao:
        return "Sessão não encontrada para esta mesa", 404

    # PEDIDOS DA SESSÃO
    pedidos = db.execute("""
        SELECT * FROM pedidos
        WHERE sessao_id = ?
        ORDER BY id DESC
    """, (sessao["id"],)).fetchall()

    total = sum(p["total"] for p in pedidos)

    # PAGAMENTOS DA SESSÃO
    pagamentos = db.execute("""
        SELECT * FROM mesa_pagamentos
        WHERE sessao_id = ?
        ORDER BY id ASC
    """, (sessao["id"],)).fetchall()

    total_pago = sum(p["valor"] for p in pagamentos)
    troco_total = sum(p["troco"] for p in pagamentos)

    # DESCONTO (ainda não aplicado → é definido na finalização)
    desconto = 0

    total_final = max(total - desconto, 0)

    saldo_restante = max(total_final - total_pago, 0)

    return render_template(
        "fechar_conta.html",
        mesa=mesa,
        sessao=sessao,
        pedidos=pedidos,
        pagamentos=pagamentos,
        total=total,
        total_pago=total_pago,
        troco_total=troco_total,
        desconto=desconto,
        total_final=total_final,
        saldo_restante=saldo_restante
    )


@bp_public.route("/mesa/<int:mesa_id>/pagar", methods=["POST"])
def mesa_pagar(mesa_id):
    db = get_db()
    dados = request.json

    sessao_id = dados.get("sessao_id")
    forma = dados.get("forma")
    valor_recebido = float(dados.get("valor", 0))

    # ==========================================
    # 1) Buscar desconto salvo na sessão
    # ==========================================
    sessao = db.execute("""
        SELECT desconto
        FROM mesas_sessoes
        WHERE id = ?
    """, (sessao_id,)).fetchone()

    desconto = sessao["desconto"] if sessao else 0.0

    # ==========================================
    # 2) Total da mesa
    # ==========================================
    pedidos = db.execute("""
        SELECT total FROM pedidos
        WHERE sessao_id = ?
    """, (sessao_id,)).fetchall()

    total_mesa = sum(p["total"] for p in pedidos)

    # ==========================================
    # 3) Pagamentos anteriores
    # ==========================================
    pagamentos_anteriores = db.execute("""
        SELECT valor, troco
        FROM mesa_pagamentos
        WHERE sessao_id = ?
    """, (sessao_id,)).fetchall()

    total_pago = sum(p["valor"] for p in pagamentos_anteriores)
    troco_total = sum(p["troco"] for p in pagamentos_anteriores)

    # ==========================================
    # 4) Aplicar desconto
    # ==========================================
    total_com_desconto = max(total_mesa - desconto, 0)

    # ==========================================
    # 5) Saldo antes do pagamento
    # ==========================================
    saldo_restante = max(total_com_desconto - total_pago, 0)

    # ==========================================
    # 6) Validar valor
    # ==========================================
    if valor_recebido <= 0:
        return {"ok": False, "erro": "Valor inválido."}

    # ==========================================
    # 7) Calcular pagamento + troco
    # ==========================================
    if valor_recebido <= saldo_restante:
        valor_pagamento = valor_recebido
        troco = 0
    else:
        valor_pagamento = saldo_restante
        troco = valor_recebido - saldo_restante

    # ==========================================
    # 8) Registrar pagamento
    # ==========================================
    db.execute("""
        INSERT INTO mesa_pagamentos (sessao_id, forma, valor, troco, desconto, data_hora)
        VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (sessao_id, forma, valor_pagamento, troco, desconto))
    db.commit()

    # ==========================================
    # 9) Recalcular totais para retornar ao front
    # ==========================================
    total_pago += valor_pagamento
    troco_total += troco
    saldo_restante = max(total_com_desconto - total_pago, 0)

    return {
        "ok": True,
        "total_mesa": total_mesa,
        "total_pago": total_pago,
        "saldo_restante": saldo_restante,
        "troco_total": troco_total,
        "troco": troco
    }
@bp_public.route("/mesa/<int:mesa_id>/pagamento/<int:pagamento_id>/excluir", methods=["POST"])
def excluir_pagamento(mesa_id, pagamento_id):
    db = get_db()

    pagamento = db.execute("""
        SELECT id, sessao_id
        FROM mesa_pagamentos
        WHERE id = ?
    """, (pagamento_id,)).fetchone()

    if not pagamento:
        return {"ok": False, "erro": "Pagamento não encontrado"}, 404

    # Segurança extra: garante que o pagamento pertence à mesa
    sessao = db.execute("""
        SELECT id
        FROM mesas_sessoes
        WHERE id = ? AND mesa_id = ? AND fechada_em IS NULL
    """, (pagamento["sessao_id"], mesa_id)).fetchone()

    if not sessao:
        return {"ok": False, "erro": "Sessão inválida ou já fechada"}, 400

    db.execute("DELETE FROM mesa_pagamentos WHERE id = ?", (pagamento_id,))
    db.commit()

    return {"ok": True}

@bp_public.route("/mesa/<int:mesa_id>/desconto", methods=["POST"])
def mesa_definir_desconto(mesa_id):
    db = get_db()
    dados = request.json

    sessao_id = dados.get("sessao_id")
    desconto = float(dados.get("desconto", 0))

    db.execute("""
        UPDATE mesas_sessoes
        SET desconto = ?
        WHERE id = ?
    """, (desconto, sessao_id))

    db.commit()

    return {"ok": True}

@bp_public.route("/mesa/<int:mesa_id>/fechar/confirmar", methods=["POST"])
def confirmar_fechamento(mesa_id):
    db = get_db()

    sessao_id = int(request.form["sessao_id"])
    pagamento_label = request.form.get("pagamento", "Mesclado")
    observacao = request.form.get("observacao", "").strip()

    # -------------------------------------------
    # 1) Buscar sessão + desconto gravado
    # -------------------------------------------
    sessao = db.execute("""
        SELECT desconto
        FROM mesas_sessoes
        WHERE id = ?
    """, (sessao_id,)).fetchone()

    desconto = float(sessao["desconto"]) if (sessao and sessao["desconto"] is not None) else 0.0
    if desconto < 0:
        desconto = 0.0

    # -------------------------------------------
    # 2) Buscar MESA (para imprimir nome/numero)
    # -------------------------------------------
    mesa = db.execute("""
        SELECT *
        FROM mesas
        WHERE id = ?
    """, (mesa_id,)).fetchone()

    # -------------------------------------------
    # 3) Buscar pedidos da sessão
    # -------------------------------------------
    pedidos = db.execute("""
        SELECT * FROM pedidos 
        WHERE sessao_id = ?
    """, (sessao_id,)).fetchall()

    total = sum(p["total"] for p in pedidos)

    # -------------------------------------------
    # 4) Buscar pagamentos
    # -------------------------------------------
    pagamentos = db.execute("""
        SELECT forma, valor, troco, data_hora 
        FROM mesa_pagamentos
        WHERE sessao_id = ?
        ORDER BY id ASC
    """, (sessao_id,)).fetchall()

    total_pago = sum(p["valor"] for p in pagamentos)
    troco_total = sum(p["troco"] for p in pagamentos)

    # -------------------------------------------
    # 5) Total final com desconto
    # -------------------------------------------
    total_final = max(total - desconto, 0)

    # -------------------------------------------
    # 6) Verificar se pode fechar
    # -------------------------------------------
    if total_pago + 0.001 < total_final:
        return (
            f"Ainda falta pagamento.\n"
            f"Total Final: R$ {total_final:.2f}\n"
            f"Pago: R$ {total_pago:.2f}",
            400
        )

    # -------------------------------------------
    # 7) Registrar fechamento (histórico)
    # -------------------------------------------
    db.execute("""
        INSERT INTO mesa_fechamentos (
            sessao_id, total, desconto, total_final,
            recebido, troco, observacao
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        sessao_id,
        total,
        desconto,
        total_final,
        total_pago,
        troco_total,
        observacao
    ))

    # -------------------------------------------
    # 8) Finaliza sessão e pedidos
    # -------------------------------------------
    db.execute("""
        UPDATE mesas_sessoes
        SET fechada_em = ?, atendente = ?
        WHERE id = ?
    """, (datetime.now(), pagamento_label, sessao_id))

    db.execute("""
        UPDATE pedidos
        SET status = 'finalizado'
        WHERE sessao_id = ?
    """, (sessao_id,))

    db.commit()

    # -------------------------------------------
    # 9) IMPRESSÃO DO FECHAMENTO (ELGIN i9)
    # -------------------------------------------
    if IMPRIMIR_FECHAMENTO:
        try:
            from escpos.printer import Network
            p = Network(PRINTER_IP)

            # Cabeçalho
            p.set(align='center', bold=True, height=2, width=2)
            p.text("FECHAMENTO DE MESA\n")
            p.set(align='center', bold=False, height=1, width=1)
            p.text("--------------------------------\n")

            nome_mesa = mesa["nome"] if mesa and "nome" in mesa.keys() else str(mesa_id)
            p.text(f"MESA: {nome_mesa}\n")
            p.text(f"ID Mesa: {mesa_id}\n")
            p.text(f"SESSÃO: {sessao_id}\n")
            p.text(f"PAGAMENTO: {pagamento_label}\n")
            p.text("--------------------------------\n\n")

            # Listar pedidos + itens
            p.set(align='left')
            for ped in pedidos:
                p.text(f"Pedido #{ped['id']}  R$ {ped['total']:.2f}\n")

                itens = db.execute("""
                    SELECT produto, qtd, subtotal
                    FROM pedido_itens 
                    WHERE pedido_id = ?
                """, (ped["id"],)).fetchall()

                for it in itens:
                    p.text(f"  {it['qtd']}x {it['produto']}  R$ {it['subtotal']:.2f}\n")

                p.text("\n")

            p.text("--------------------------------\n")

            # Pagamentos detalhados
            p.text("PAGAMENTOS:\n")
            for pg in pagamentos:
                linha = f"{pg['forma']}: R$ {pg['valor']:.2f}"
                if pg["troco"] > 0:
                    linha += f" (Troco R$ {pg['troco']:.2f})"
                p.text(linha + "\n")

            p.text("--------------------------------\n")

            # Totais finais
            p.set(bold=True)
            p.text(f"TOTAL CONSUMO: R$ {total:.2f}\n")
            p.text(f"DESCONTO:      R$ {desconto:.2f}\n")
            p.text(f"TOTAL FINAL:   R$ {total_final:.2f}\n")
            p.text(f"RECEBIDO:      R$ {total_pago:.2f}\n")
            p.text(f"TROCO TOTAL:   R$ {troco_total:.2f}\n")
            p.set(bold=False)

            p.text("--------------------------------\n")

            if observacao:
                p.text(f"Obs: {observacao}\n")

            p.text("\nObrigado pela preferência!\n")
            p.text("Volte sempre :)\n\n")

            p.cut()

        except Exception as e:
            print("🔥 ERRO AO IMPRIMIR FECHAMENTO:", e)

    # -------------------------------------------
    # 10) Redireciona para painel de mesas
    # -------------------------------------------
    return redirect("/admin/mesas/painel")


# ======================================
#  TELA DA MESA
# ======================================
@bp_public.route("/mesa/<int:mesa_id>")
def mesa_detalhes(mesa_id):
    db = get_db()

    mesa = db.execute("SELECT * FROM mesas WHERE id = ?", (mesa_id,)).fetchone()

    sessao = db.execute("""
        SELECT * FROM mesas_sessoes 
        WHERE mesa_id = ? AND fechada_em IS NULL
    """, (mesa_id,)).fetchone()

    if not sessao:
        return "Mesa sem sessão aberta", 400

    pedidos = db.execute("""
        SELECT * FROM pedidos
        WHERE sessao_id = ?
        ORDER BY id DESC
    """, (sessao["id"],)).fetchall()

    # Carregar itens
    itens = {}
    for p in pedidos:
        itens[p["id"]] = db.execute("""
            SELECT * FROM pedido_itens WHERE pedido_id = ?
        """, (p["id"],)).fetchall()

    return render_template(
        "mesa.html",
        mesa=mesa,
        sessao=sessao,
        pedidos=pedidos,
        itens=itens
    )
@bp_public.route("/mesa/<int:mesa_id>/pedido")
def mesa_pedido(mesa_id):
    db = get_db()

    mesa = db.execute("SELECT * FROM mesas WHERE id = ?", (mesa_id,)).fetchone()

    # Verifica sessão aberta
    sessao = db.execute("""
        SELECT * FROM mesas_sessoes
        WHERE mesa_id = ? AND fechada_em IS NULL
    """, (mesa_id,)).fetchone()

    if not sessao:
        return redirect(f"/admin/mesa/{mesa_id}/abrir")

    categorias = db.execute("SELECT * FROM categorias ORDER BY ordem").fetchall()
    produtos = db.execute("""
        SELECT p.*, c.nome AS categoria, c.cor, p.id AS produto_id
        FROM produtos p 
        LEFT JOIN categorias c ON p.categoria_id = c.id
    """).fetchall()

    return render_template(
        "cardapio_mesa.html",
        mesa=mesa,
        sessao=sessao,
        categorias=categorias,
        produtos=produtos
    )

@bp_public.route("/")
def index():
    db = get_db()

    categorias = db.execute("""
        SELECT * FROM categorias
        ORDER BY ordem ASC
    """).fetchall()


    produtos = db.execute("""
        SELECT *
        FROM produtos
        ORDER BY id DESC
    """).fetchall()

    return render_template("index.html",
                           categorias=categorias,
                           produtos=produtos)


@bp_public.route("/api/pedido/mesa", methods=["POST"])
def api_pedido_mesa():
    db = get_db()
    dados = request.json

    mesa_id = dados["mesa_id"]
    sessao_id = dados["sessao_id"]
    itens = dados["itens"]
    obs_geral = dados.get("obs_geral", "").strip()

    # Calcular total
    total = sum(i["preco"] * i["qtd"] for i in itens)

    # Criar pedido
    db.execute("""
        INSERT INTO pedidos (sessao_id, total, observacao, status, data_hora)
        VALUES (?, ?, ?, 'novo', CURRENT_TIMESTAMP)
    """, (sessao_id, total, obs_geral))

    pedido_id = db.execute("SELECT last_insert_rowid()").fetchone()[0]

    # Inserir itens
    for it in itens:
        subtotal = it["preco"] * it["qtd"]
        db.execute("""
            INSERT INTO pedido_itens (pedido_id, produto, preco, qtd, subtotal)
            VALUES (?, ?, ?, ?, ?)
        """, (pedido_id, it["nome"], it["preco"], it["qtd"], subtotal))

    db.commit()

    # =========================================
    # 🔥 IMPRESSÃO AUTOMÁTICA NA COZINHA
    # =========================================

    if IMPRIMIR_COZINHA:
        try:
            from escpos.printer import Network
            p = Network(PRINTER_IP)

            # Cabeçalho
            p.set(align='center', bold=True, width=2)
            p.text(" NOVO PEDIDO \n")
            p.set(align='center', bold=False, width=1)
            p.text("-----------------------------\n")
            p.text(f"MESA: {mesa_id}\n")
            p.text(f"PEDIDO: #{pedido_id}\n")
            p.text(f"SESSÃO: {sessao_id}\n")
            p.text("-----------------------------\n\n")

            # Itens
            p.set(align='left', bold=True)
            for it in itens:
                p.text(f"{it['qtd']}x {it['nome']}\n")
                if it.get("obs", "").strip():
                    p.set(bold=False)
                    p.text(f"   Obs: {it['obs']}\n")
                    p.set(bold=True)
            p.set(bold=False)

            # Observação geral
            if obs_geral:
                p.text("\n-----------------------------\n")
                p.text(f"Obs geral: {obs_geral}\n")

            p.text("\n-----------------------------\n")
            p.text("Enviar para preparo imediatamente\n")
            p.text("-----------------------------\n\n")

            p.cut()

        except Exception as e:
            print("\n🚨 ERRO AO IMPRIMIR (modo cozinha):")
            print(e)
            print("Cupom da cozinha SIMULADO abaixo:\n")

            print("====== PEDIDO COZINHA ======")
            print(f"MESA: {mesa_id}")
            print(f"PEDIDO #{pedido_id}")
            for it in itens:
                print(f"{it['qtd']}x {it['nome']}")
                if it.get("obs"):
                    print(f"   Obs: {it['obs']}")
            if obs_geral:
                print(f"Obs geral: {obs_geral}")
            print("============================\n")

    else:
        print("\n=== IMPRESSÃO DE COZINHA DESATIVADA ===")
        print(f"Pedido #{pedido_id} da Mesa {mesa_id}")
        print("Itens:")
        for it in itens:
            print(f"{it['qtd']}x {it['nome']}")
            if it.get("obs"):
                print(f"   Obs: {it['obs']}")
        if obs_geral:
            print(f"Obs geral: {obs_geral}")
        print("========================================\n")

    return {"status": "ok", "pedido_id": pedido_id}


@bp_public.route("/api/mesa/<int:mesa_id>/status")
def api_status_mesa(mesa_id):
    db = get_db()

    # Ver mesa
    mesa = db.execute("SELECT * FROM mesas WHERE id = ?", (mesa_id,)).fetchone()

    # Buscar sessão aberta
    sessao = db.execute("""
        SELECT * FROM mesas_sessoes
        WHERE mesa_id = ? AND fechada_em IS NULL
    """, (mesa_id,)).fetchone()

    if not sessao:
        return {"status": "fechada"}

    # Buscar pedidos da sessão
    pedidos = db.execute("""
        SELECT id, total, status, data_hora
        FROM pedidos
        WHERE sessao_id = ?
        ORDER BY id DESC
    """, (sessao["id"],)).fetchall()

    lista_pedidos = []
    for p in pedidos:
        itens = db.execute("""
            SELECT produto, qtd, subtotal
            FROM pedido_itens
            WHERE pedido_id = ?
        """, (p["id"],)).fetchall()

        lista_pedidos.append({
            "id": p["id"],
            "total": p["total"],
            "status": p["status"],
            "data_hora": p["data_hora"],
            "itens": [
                {
                    "produto": i["produto"],
                    "qtd": i["qtd"],
                    "subtotal": i["subtotal"]
                }
                for i in itens
            ]
        })

    return {
        "status": "aberta",
        "mesa": mesa["nome"],
        "sessao_id": sessao["id"],
        "pedidos": lista_pedidos
    }

@bp_public.route("/api/pedido/novo", methods=["POST"])
def api_pedido_novo():
    db = get_db()
    dados = request.get_json() or {}

    cliente = dados.get("cliente", "").strip()
    telefone = dados.get("telefone", "").strip()
    endereco = dados.get("endereco", "").strip()
    pagamento = dados.get("pagamento", "").strip()
    observacao = dados.get("observacao", "").strip()
    itens = dados.get("itens", [])

    if not cliente or not telefone or not endereco or not itens:
        return jsonify({"ok": False, "erro": "Dados incompletos."}), 400

    total = 0.0
    for item in itens:
        preco = float(item.get("preco", 0))
        qtd = int(item.get("qtd", 1))
        total += preco * qtd

    cur = db.cursor()
    cur.execute(
        """
        INSERT INTO pedidos (
            cliente, telefone, endereco, pagamento,
            observacao, total, status, data_hora
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            cliente,
            telefone,
            endereco,
            pagamento,
            observacao,
            total,
            "novo",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ),
    )
    pedido_id = cur.lastrowid

    for item in itens:
        nome = item.get("nome")
        preco = float(item.get("preco", 0))
        qtd = int(item.get("qtd", 1))
        subtotal = preco * qtd

        cur.execute(
            """
            INSERT INTO pedido_itens (
                pedido_id, produto, preco, qtd, subtotal
            ) VALUES (?, ?, ?, ?, ?)
            """,
            (pedido_id, nome, preco, qtd, subtotal),
        )

    db.commit()
    # =========================================
    # 🔥 IMPRESSÃO AUTOMÁTICA (DELIVERY)
    # =========================================
    if IMPRIMIR_COZINHA:
        try:
            from escpos.printer import Network
            p = Network(PRINTER_IP)

            # Cabeçalho
            p.set(align='center', bold=True, width=2)
            p.text(" NOVO PEDIDO DELIVERY \n")
            p.set(align='center', bold=False, width=1)
            p.text("-----------------------------\n")
            p.text(f"PEDIDO: #{pedido_id}\n")
            p.text(f"CLIENTE: {cliente}\n")
            p.text(f"TEL: {telefone}\n")
            p.text(f"ENDEREÇO: {endereco}\n")
            p.text("-----------------------------\n\n")

            # Itens
            p.set(align='left', bold=True)
            for item in itens:
                p.text(f"{item['qtd']}x {item['nome']}\n")
                if item.get("obs", "").strip():
                    p.set(bold=False)
                    p.text(f"   Obs: {item['obs']}\n")
                    p.set(bold=True)

            p.set(bold=False)

            # Observação geral do pedido
            if observacao:
                p.text("\n-----------------------------\n")
                p.text(f"Obs geral: {observacao}\n")

            p.text("\n-----------------------------\n")
            p.text("Enviar para preparo imediatamente\n")
            p.text("-----------------------------\n\n")

            p.cut()

        except Exception as e:
            print("\n🚨 ERRO AO IMPRIMIR DELIVERY:")
            print(e)
            print("Cupom delivery SIMULADO abaixo:\n")

            print("====== PEDIDO DELIVERY ======")
            print(f"CLIENTE: {cliente}")
            print(f"TEL: {telefone}")
            print(f"ENDEREÇO: {endereco}")
            print(f"PEDIDO #{pedido_id}")
            for item in itens:
                print(f"{item['qtd']}x {item['nome']}")
                if item.get("obs"):
                    print(f"   Obs: {item['obs']}")
            if observacao:
                print(f"Obs geral: {observacao}")
            print("============================\n")

    return jsonify({"ok": True, "pedido_id": pedido_id})
