from flask import Flask, Response
from flask_session import Session
#from flask_sqlalchemy import SQLAlchemy
#from sqlalchemy.pool import QueuePool


import os

#db = SQLAlchemy()

def create_app():
    app = Flask(__name__)

    # Configure Flask-Session
    #app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///BinaryTaskExp2.db'

    #app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    #    'pool_size': 35,
    #    'max_overflow':25,
    #    'pool_recycle': 120,
    #    'pool_timeout': 120,
    #    'pool_pre_ping': True
    #    }


    app.config['SECRET_KEY'] = os.urandom(32)
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['SESSION_PERMANENT'] = False
    
    app.config['SESSION_COOKIE_SAMESITE'] = 'None'

    #db.init_app(app)



    from binarytask import home_bp, task_bp, attention_failed_bp, thank_you_bp, personalize_bp, process_decays_bp
    #app.register_blueprint(testing_bp)
    app.register_blueprint(home_bp)
    app.register_blueprint(task_bp)
    app.register_blueprint(process_decays_bp)
    app.register_blueprint(personalize_bp)
    app.register_blueprint(attention_failed_bp)
    app.register_blueprint(thank_you_bp)

    # Handle favicon.ico requests
    @app.route('/favicon.ico')
    def favicon():
        return Response(status=200)

    Session(app)

    #with app.app_context():
        #db.create_all()


        # Printing configurations
    #print("Application Configurations:")
    #for key, value in app.config.items():
    #    print(f"{key}: {value}")

    return app
