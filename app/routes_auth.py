from flask import Blueprint, render_template, request, redirect, session, flash, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from .db import get_db
from functools import wraps
bp_auth = Blueprint("auth", __name__)


@bp_auth.route("/login", methods=["GET", "POST"])
def login():
    # Se já estiver logado, manda direto pro painel
    if "user_id" in session:
        return redirect("/painel")

    if request.method == "POST":
        username = request.form["username"].strip()
        senha = request.form["senha"].strip()

        db = get_db()
        user = db.execute(
            "SELECT * FROM usuarios WHERE username = ?",
            (username,)
        ).fetchone()

        if not user or not check_password_hash(user["senha_hash"], senha):
            flash("Usuário ou senha inválidos!", "erro")
            return redirect("/login")

        session["user_id"] = user["id"]
        session["username"] = user["username"]
        session["role"] = user["role"]

        return redirect("/painel")

    return render_template("login.html")


def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "user_id" not in session:
            return redirect("/login")
        return f(*args, **kwargs)
    return wrap


@bp_auth.route("/logout")
def logout():
    session.clear()
    return redirect("/login")



# ...

@bp_auth.route("/alterar_senha", methods=["GET", "POST"])
def alterar_senha():
    # Só altera senha se estiver logado
    if "user_id" not in session:
        return redirect("/login")

    if request.method == "POST":
        senha_atual = request.form["senha_atual"].strip()
        nova_senha = request.form["nova_senha"].strip()
        confirmar = request.form["confirmar"].strip()

        if nova_senha != confirmar:
            flash("As senhas não conferem!", "erro")
            return redirect("/alterar_senha")

        db = get_db()
        user = db.execute("SELECT * FROM usuarios WHERE id=?", (session["user_id"],)).fetchone()

        # Confere senha atual
        if not check_password_hash(user["senha_hash"], senha_atual):
            flash("Senha atual incorreta!", "erro")
            return redirect("/alterar_senha")

        # Atualiza senha
        novo_hash = generate_password_hash(nova_senha)
        db.execute("UPDATE usuarios SET senha_hash=? WHERE id=?", (novo_hash, session["user_id"]))
        db.commit()

        flash("Senha alterada com sucesso!", "sucesso")
        return redirect("/painel")

    return render_template("alterar_senha.html")
