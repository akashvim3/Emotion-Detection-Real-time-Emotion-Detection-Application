from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_socketio import SocketIO
from flask_cors import CORS
from flask_jwt_extended import JWTManager
import redis
import os

db = SQLAlchemy()
socketio = SocketIO()
redis_client = redis.Redis.from_url(os.getenv('REDIS_URL', 'redis://localhost:6379'))
jwt = JWTManager()


def create_app():
    app = Flask(__name__)

    # Configuration
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///emotion_detection.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY', 'jwt-secret')
    app.config['REDIS_URL'] = os.getenv('REDIS_URL', 'redis://localhost:6379')

    # Initialize extensions
    db.init_app(app)
    jwt.init_app(app)
    CORS(app, origins=['http://localhost:3000'])
    socketio.init_app(app, cors_allowed_origins=['http://localhost:3000'], async_mode='threading')

    # Register blueprints
    from app.api.sessions import sessions_bp
    from app.api.participants import participants_bp
    from app.api.models import models_bp

    app.register_blueprint(sessions_bp, url_prefix='/api/sessions')
    app.register_blueprint(participants_bp, url_prefix='/api/participants')
    app.register_blueprint(models_bp, url_prefix='/api/models')

    # Register socket handlers
    from app.socket_handlers import register_socket_handlers
    register_socket_handlers(socketio)

    # Create tables
    with app.app_context():
        db.create_all()

    return app
