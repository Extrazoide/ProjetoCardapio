import os
from flask import Flask
from .routes_public import bp_public
from .routes_admin import bp_admin
from .db import create_tables


def create_app():
    # =====================================
    #   CONFIG BÁSICA
    # =====================================
    app = Flask(__name__)

    # Caminho absoluto do projeto
    app.config["BASE_DIR"] = os.path.dirname(os.path.abspath(__file__))

    # Local onde ficará o banco
    app.config["DB_PATH"] = os.path.join(app.config["BASE_DIR"], "..", "banco.db")

    # =====================================
    #   CRIAR TABELAS (SE NECESSÁRIO)
    # =====================================
    create_tables()

    # =====================================
    #   REGISTRAR ROTAS (BLUEPRINTS)
    # =====================================
    app.register_blueprint(bp_public)
    app.register_blueprint(bp_admin)

    return app
