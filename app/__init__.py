import os
from flask import Flask
from .db import init_db
from .routes_public import bp_public
from .routes_admin import bp_admin
from .routes_auth import bp_auth   # importante!

def create_app():
    app = Flask(__name__)

    # 🔐 Secret Key obrigatória para sessões
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "MINHA_CHAVE_SECRETA_SUPER_FORTE_123")

    # Caminho base / banco
    base_dir = os.path.dirname(os.path.abspath(__file__))
    app.config["DB_PATH"] = os.path.join(base_dir, "..", "banco.db")

    # Inicializar banco
    init_db(app)

    # Registrar blueprints
    app.register_blueprint(bp_public)
    app.register_blueprint(bp_admin)
    app.register_blueprint(bp_auth)  # <<< AGORA LOGIN FUNCIONA

    return app
