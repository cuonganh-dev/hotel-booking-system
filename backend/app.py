# Khởi tạo ứng dụng Flask REST API và gắn 5 blueprint
import os
from flask import Flask
from backend.auth_routes import auth_bp
from backend.room_routes import room_bp
from backend.booking_routes import booking_bp
from backend.catalog_routes import catalog_bp
from backend.billing_routes import billing_bp


def create_app():
    flask_app = Flask(__name__)
    flask_app.secret_key = os.environ.get("FLASK_SECRET_KEY") or os.urandom(32)
    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(room_bp)
    flask_app.register_blueprint(booking_bp)
    flask_app.register_blueprint(catalog_bp)
    flask_app.register_blueprint(billing_bp)
    return flask_app


app = create_app()
