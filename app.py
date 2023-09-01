from flask import Flask
from flask_session import Session
from flask_sqlalchemy import SQLAlchemy

import os

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)

    # Configure Flask-Session
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///BinaryTaskMaria.db'
    app.config['SECRET_KEY'] = os.urandom(32)
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['SESSION_PERMANENT'] = False

    db.init_app(app)

    Session(app)

    with app.app_context():
        db.create_all()

    return app
