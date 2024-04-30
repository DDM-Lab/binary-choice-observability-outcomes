from flask import Flask, Response
from flask_session import Session
from database import UserDetails_Model, UserData_Model, IBLdata_Model,UserBehavior_Model,DynamicThreshold_Model, FittingMetric_Model, TrialDetails_User

import os


# Instantiat e UserDetails_Model 
user_details_model = UserDetails_Model()
user_data_model = UserData_Model()
ibl_data_model = IBLdata_Model()
user_behavior_data_model = UserBehavior_Model()
dynamic_threshold_data_model = DynamicThreshold_Model()
fitting_data_model = FittingMetric_Model()
trial_details_user = TrialDetails_User()

def create_app():
    app = Flask(__name__)

    app.config['SECRET_KEY'] = os.urandom(32)
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['SESSION_PERMANENT'] = False
    
    app.config['SESSION_COOKIE_SAMESITE'] = 'None'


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

    return app
