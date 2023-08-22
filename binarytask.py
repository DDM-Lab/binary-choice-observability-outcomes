from flask import Flask, render_template, request, redirect, url_for, session, jsonify, make_response
from redis import Redis
from forms import ButtonFormHome, ButtonFormTask
from ibl_model import IBL_Model
from datetime import datetime, timedelta
from singleton import GlobalState
import csv
import os
import random
import time
import uuid
import json
import pyibl

app = Flask(__name__)

# Configure Flask-Session

app.config['SECRET_KEY'] = '0a45f7a88f73b4eb'


# Define global variables for rounds and trials
totalRounds = 4
totalTrials = 5

button_names = ['A', 'B']
random.shuffle(button_names)

NOISE = 0.25
DECAY = 0.5
DEFAULT_UTILITY = 30
agent = pyibl.Agent(f"BT_AB", default_utility=DEFAULT_UTILITY, decay=DECAY, noise=NOISE, default_utility_populates=True)

global_state = GlobalState()
global_state.update_value("agent", agent)  # Update global variable

def generate_user_id():
    user_id = str(uuid.uuid4())
    user_id = user_id.replace('-', '')  # Remove dashes from UUID
    return str(user_id[:6])  # Return the first 6 characters of the UUID as string

def is_unique(user_id, existing_ids):
    return user_id not in existing_ids

def get_existing_ids():
    if not os.path.exists('GameFiles'):
        os.makedirs('GameFiles')

    file_path = os.path.abspath(os.path.join('GameFiles', 'user_ids.txt'))

    with open(file_path, 'a+', os.O_CREAT | os.O_RDWR) as file:
        existing_ids = file.read().splitlines()
    return existing_ids


def generate_and_store_user_id():
    existing_ids = get_existing_ids()

    while True:
        user_id = generate_user_id()
        if is_unique(user_id, existing_ids):
            break

    with open('GameFiles/user_ids.txt', 'a') as file:
        file.write(user_id + '\n')

    return user_id

def save_participant_dataCSV(data):
    if not os.path.exists('GameFiles'):
        os.makedirs('GameFiles')

    csv_path = 'GameFiles/button_clicks.csv'
    write_headers = not os.path.exists(csv_path)
    
    print("======= ")
    print("Data received to store = ",data)

    with open(csv_path, 'a', newline='') as csvfile:
        csvwriter = csv.writer(csvfile)
        if write_headers:
            csvwriter.writerow(['MturkID','UserID', 'IP Address','Condition','Round', 'Trial', 'Button Clicked', 'Button Side'])
        for row in data:
            csvwriter.writerow(row)

# Define a function to reset user data and redirect to the home page
def reset_and_redirect():
    # Clear cookies by setting their expiration date to a past time
    response = make_response(redirect(url_for('home')))
    cookies_to_clear = ['user_id', 'session']  # Add other cookie names as needed
    for cookie_name in cookies_to_clear:
        response.set_cookie(cookie_name, '', expires=0)
    return response

@app.route('/', methods=['GET', 'POST'])
@app.route('/home', methods=['GET', 'POST'])
def home():
    form = ButtonFormHome()
    # Calculate the expiration time (30 minutes from now)
    expiration_time = datetime.utcnow() + timedelta(minutes=30)
    global agent

    if request.method == 'POST':
        user_id = generate_and_store_user_id()

        ibl = IBL_Model("mturkid_001",user_id, "IBL_Inc", 'Left' if 'B' == button_names[0] else 'Right')
        global_state.update_value("ibldata", ibl)  # Update global variable

        # Create initial session data
        """ initial_session_data = {
            'mturk_id': "mturkid_001",
            'user_id': user_id,
            'ipaddress':request.remote_addr,
            'condition':'IBL_Inc',
            'currentRound': 1,
            'currentTrial': 1,
            'participant_data': [],
            'ibl_data': ibl.to_dict()  # Serialize IBL_Model to a dictionary
   
        } """
        initial_session_data = {
            'mturk_id': "mturkid_001",
            'user_id': user_id,
            'ipaddress':request.remote_addr,
            'condition':'IBL_Inc',
            'currentRound': 1,
            'currentTrial': 1,
            'participant_data': []
        }

        # Convert session data to JSON string
        session_data_json = json.dumps(initial_session_data)
        
        print("session_data_json=",session_data_json)
        
        # Set user_id cookie with session data
        response = make_response(redirect(url_for('task')))
        response.set_cookie('user_id', session_data_json, expires=expiration_time, httponly=True)

        return response

    return render_template('index.html', form=form)


@app.route('/task', methods=['GET', 'POST'])
def task():
    global totalRounds, totalTrials, button_names, user_id
    
    form = ButtonFormTask()
    value1 = global_state.get_value("agent")
    value2 = global_state.get_value("ibldata")
    
    form.button1.label.text = button_names[0]
    form.button2.label.text = button_names[1]
    
    # Retrieve session data from the user_id cookie
    user_id_cookie = request.cookies.get('user_id')
    
    if user_id_cookie:
        user_session_data = json.loads(user_id_cookie)
        mturk_id = user_session_data['mturk_id']
        user_id = user_session_data['user_id']
        user_ipaddress = user_session_data['ipaddress'] 
        condition = user_session_data['condition'] 
        currentRound = user_session_data.get('currentRound', 1)
        currentTrial = user_session_data.get('currentTrial', 1)
        participant_data = user_session_data.get('participant_data', [])
        # Deserialize IBL_Model from the dictionary
        #ibl_data_dict = user_session_data['ibl_data']

        #print("ibl_data_dict =", ibl_data_dict)
        #iblData = IBL_Model.from_dict(ibl_data_dict)
        #print("ibl_instance =", iblData)
    else:
        reset_and_redirect()
    
    # request.method == 'GET' or ('Referer' in request.headers and request.headers['Referer'] == request.url)   
    if request.method == 'GET' and participant_data !=[]:
        print("Getting in the GET")
        return reset_and_redirect()


    # Generate a unique timestamp
    random_query_param = int(time.time())
    
    if request.method == 'POST' and form.validate_on_submit():
        button_clicked = button_names[0] if form.button1.data else button_names[1]
        button_side = 'Left' if button_clicked == button_names[0] else 'Right'
        participant_data.append((mturk_id,user_id, user_ipaddress, condition, currentRound, currentTrial, button_clicked, button_side))

        #print("\n Before agent = ", agent.name)
        #new_participantACC, agent = iblData.runFitModel(agent, button_clicked, 500, 10)
        new_participantACC, agent1 = value2.runFitModel(value1, button_clicked, 500, 10)
        #print("Updated participantACC:", new_participantACC)
        #print("Updated agent:", agent)
        global_state.update_value("agent", agent1)
        global_state.update_value("ibldata", value2)
        
        currentTrial += 1
        if currentTrial > totalTrials:
            currentTrial = 1
            currentRound += 1
            if currentRound > totalRounds:
                print("=== Rounds are over ===")
                print("=== Data send to store === ", participant_data)
                print("=== === ===")
                save_participant_dataCSV(participant_data)
                
                response = make_response(redirect(url_for('thank_you')))
                #print("REDIRECT = ", response)
                response.set_cookie('user_id', '', expires=0)
                return response

        # Update the user's session data in the user_id cookie
        user_session_data['currentRound'] = currentRound
        user_session_data['currentTrial'] = currentTrial
        user_session_data['participant_data'] = participant_data
        #user_session_data['ibl_data'] = iblData.to_dict()  # Serialize IBL_Model to a dictionary

        # Convert updated session data to JSON string
        updated_session_data_json = json.dumps(user_session_data)

        # Set user_id cookie with updated session data
        response = make_response(render_template('task.html', form=form, currentRound=currentRound, currentTrial=currentTrial,
                                                 totalRounds=totalRounds, totalTrials=totalTrials, button_names=button_names,
                                                 random_query_param=random_query_param, user_id=user_id,
                                                 participant_data=participant_data, condition=condition, agent=agent1, new_participantACC=new_participantACC))
        response.set_cookie('user_id', updated_session_data_json, httponly=True)
        
        return response

    return render_template('task.html', form=form, currentRound=currentRound, currentTrial=currentTrial,
                           totalRounds=totalRounds, totalTrials=totalTrials, button_names=button_names,
                           random_query_param=random_query_param, user_id=user_id,
                           participant_data=participant_data, condition=condition, agent=value1, new_participantACC=[])

@app.route('/thank-you')
def thank_you():
    # Clear the user_id cookie by setting its expiration time to a past value
    response = make_response(render_template('thank_you.html'))
    response.set_cookie('user_id', '', expires=0)
    return response
    

if __name__ == '__main__':
    app.run(debug=True)
