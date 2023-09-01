from flask import Blueprint, render_template, request, redirect, url_for, make_response, session
from database import UserDetails_Model
from sqlalchemy.orm.exc import NoResultFound
from forms import ButtonFormHome
from datetime import datetime, timedelta
from ibl_model import IBL_Model
import random

from app import db

home_bp = Blueprint('home', __name__)

button_names = ['A', 'B']

@home_bp.route('/', methods=['GET', 'POST'])
@home_bp.route('/home', methods=['GET', 'POST'])
def home():
    global states
    mturk_id = request.args.get('mturk_id')  # Get the value of 'mturk_id' parameter from the URL
    # Use mturk_id in your logic
    if mturk_id:
        try:
            existing_user = UserDetails_Model.query.filter_by(mturkID=mturk_id).one()
            # If the user already exists, you might want to handle this case
            return render_template('user_exists.html')
        except NoResultFound:
            random.shuffle(button_names)
            form = ButtonFormHome(mturk_id=mturk_id)
            # Calculate the expiration time (30 minutes from now)
            expiration_time = datetime.utcnow() + timedelta(minutes=30)

            if mturk_id not in session:
                session[mturk_id] = mturk_id
                
                
            
            print(f"\nmturk_id: {session[mturk_id]}")
            
            if request.method == 'POST':
                user_id = generate_new_user_id()
                ipaddress = request.remote_addr

                available_conditions = ['UPIBL_DCI_PDF_IC_FF', 'NUPIBL_DCI_PDF_IC_FF']  # List of available conditions
                condition = choose_balanced_condition(available_conditions)
                if condition is None:
                    print("No suitable condition found.")
                else:
                    print(f"Chosen condition: {condition}")


                currentRound = 1
                currentTrial = 1

                nonStationaryPos = 'Left' if 'B' == button_names[0] else 'Right'
                trialModel = 0
                #app.config[mturk_id +'data'] = ["MturkID;ParticipantID;Condition;NonStationaryPosition;StatOutcome;NonStatOutcome;Trial;ModelChoice;UserChoice;ModelWasSyncUser;UserChoosedMaxChoice;;Option;Outcome;BlendedValue;base_level_activation;activation_noise;activation;retrieval_probability;EV_Safe;EV_Risky"]
                
                
                outcome_risky_high = 10 if '_DCI_' in condition else 1000
                datetime_value = datetime.now()

                att1_trial = 5
                att2_trial = 12

                #att1_trial = random.randrange(10,39)# trials starts at ZERO, we want to show the first attention check in the range [11-40] trials
                #att2_trial = random.randrange(60,89)# trials starts at ZERO, we want to show the second attention check in the range [61-90] trials
                att1_option= random.choice(button_names)
                att2_option = random.choice(button_names)
                att1_choice = None
                att2_choice = None
                time_att = False
                points = 0

                add_new_user_details(datetime_value, mturk_id, user_id, ipaddress, condition, button_names, nonStationaryPos, outcome_risky_high, 
                                     trialModel, currentRound, currentTrial, att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, time_att, points)


                participants_pool[mturk_id] = IBL_Model(mturkID=mturk_id, userID=user_id, condition=condition,nonStationaryPos=nonStationaryPos)

                # Convert session data to JSON string
                #session_data_json = json.dumps(initial_session_data)

                #print("session_data_json=", session_data_json)

                # Set user_id cookie with session data
                response = make_response(redirect(url_for('task',mturk_id=mturk_id)))
                response.set_cookie('user_id', expires=expiration_time, httponly=True)

                return response
    else:
        return render_template('no_mturk.html')
    
    return render_template('index.html', mturk_id=mturk_id, form=form)

def generate_user_id():
    user_id = str(uuid.uuid4())
    user_id = user_id.replace('-', '')  # Remove dashes from UUID
    # Return the first 6 characters of the UUID as string
    return str(user_id[:6])

def generate_new_user_id():
    while True:
        user_id = generate_user_id()
        try:
            existing_userID = UserDetails_Model.query.filter_by(participantID=user_id).one()
        except NoResultFound:
            break

    return user_id


# Define a function to reset user data and redirect to the home page
def reset_and_redirect():
    # Clear cookies by setting their expiration date to a past time
    response = make_response(redirect(url_for('home')))
    # Add other cookie names as needed
    cookies_to_clear = ['user_id', 'session']
    for cookie_name in cookies_to_clear:
        response.set_cookie(cookie_name, '', expires=0)
    return response

def choose_balanced_condition(available_conditions):
    # Get the counts of distinct conditions
    distinct_conditions_counts = db.session.query(UserDetails_Model.condition, func.count(UserDetails_Model.condition)).group_by(UserDetails_Model.condition).all()

    if not distinct_conditions_counts:
        return random.choice(available_conditions) if available_conditions else None

    # Create a dictionary to store the counts of conditions
    condition_counts = dict(distinct_conditions_counts)

    # Find the minimum count among conditions including the ones that dont exist in the database yet
    min_count = min(condition_counts.get(condition, float('inf')) for condition in available_conditions)

    # Filter conditions with the minimum count
    balanced_conditions = [condition for condition, count in condition_counts.items() if count == min_count]

    if not balanced_conditions:
        return random.choice(available_conditions) if available_conditions else None

    # Choose a random condition from the balanced conditions
    chosen_condition = random.choice(balanced_conditions)

    return chosen_condition
