from flask import Flask, render_template, request, redirect, url_for, make_response, session
from flask_session import Session
from forms import ButtonFormHome, ButtonFormTask
from datetime import datetime, timedelta
import csv
import os
import random
import time
import uuid
import pyibl
import numpy as np
import pandas as pd

app = Flask(__name__)

# Configure Flask-Session

app.config['SECRET_KEY'] = os.urandom(32)

app.config['SESSION_TYPE'] = 'filesystem'  # Use file-based session storage
app.config['SESSION_PERMANENT'] = False   # Sessions expire when the browser is closed

Session(app)

#IBL Model variables           
app.config['NOISE'] = 0.25
app.config['DECAY'] = 0.5
app.config['DEFAULT_UTILITY'] = 30    
app.config['TRIALS'] = 20     
app.config['totalRounds'] = 4
app.config['totalTrials'] = 5
"""app.config['agent'] = None

app.config['trial'] = 0
app.config['participantACC']=[]

# App details for each user


app.config['mturk_id'] = ""
app.config['user_id'] = ""
app.config['ipaddress'] = ""
app.config['condition'] = ""
app.config['currentRound'] = 1
app.config['currentTrial'] = 1
app.config['participant_data'] = [] """

app.config['button_names'] = ['A', 'B']

script_dir = os.path.dirname(os.path.abspath(__file__))
app.config['file_location'] = os.path.join(script_dir, "GameFiles")

if not os.path.exists(app.config['file_location']):
    os.makedirs(app.config['file_location'])



random.shuffle(app.config['button_names'])

def generate_user_id():
    user_id = str(uuid.uuid4())
    user_id = user_id.replace('-', '')  # Remove dashes from UUID
    # Return the first 6 characters of the UUID as string
    return str(user_id[:6])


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
    print("Data received to store = ", data)

    with open(csv_path, 'a', newline='') as csvfile:
        csvwriter = csv.writer(csvfile)
        if write_headers:
            csvwriter.writerow(['MturkID', 'UserID', 'IP Address', 'Condition',
                               'Round', 'Trial', 'Button Clicked', 'Button Side'])
        for row in data:
            csvwriter.writerow(row)

# Define a function to reset user data and redirect to the home page


def reset_and_redirect():
    # Clear cookies by setting their expiration date to a past time
    response = make_response(redirect(url_for('home')))
    # Add other cookie names as needed
    cookies_to_clear = ['user_id', 'session']
    for cookie_name in cookies_to_clear:
        response.set_cookie(cookie_name, '', expires=0)
    return response


@app.route('/', methods=['GET', 'POST'])
@app.route('/home', methods=['GET', 'POST'])
def home():

    mturk_id = request.args.get('mturk_id')  # Get the value of 'mturk_id' parameter from the URL
    # Use mturk_id in your logic
    if mturk_id:
        form = ButtonFormHome(mturk_id=mturk_id)
        # Calculate the expiration time (30 minutes from now)
        expiration_time = datetime.utcnow() + timedelta(minutes=30)
        if mturk_id not in session:
            session[mturk_id] = mturk_id
        
        print(f"\nmturk_id: {session[mturk_id]}")
        
        if request.method == 'POST':
            user_id = generate_and_store_user_id()

            app.config['mturk_id'] = mturk_id
            app.config[mturk_id +'user_id'] = user_id
            app.config[mturk_id +'ipaddress'] = request.remote_addr
            app.config[mturk_id +'condition'] = 'IBL_Inc'
            app.config[mturk_id +'currentRound'] = 1
            app.config[mturk_id +'currentTrial'] = 1
            app.config[mturk_id +'participant_data'] = []

            app.config[mturk_id +'nonStationaryPos'] = 'Left' if 'B' ==app.config['button_names'][0] else 'Right'
            app.config[mturk_id +'trial'] = 0
            app.config[mturk_id +'participantACC'] = []
            app.config[mturk_id +'model_user_sync'] = [0] * app.config['TRIALS']
            app.config[mturk_id +'user_max_choice'] = [0] * app.config['TRIALS']
            app.config[mturk_id +'data'] = ["MturkID;ParticipantID;Condition;NonStationaryPosition;StatOutcome;NonStatOutcome;Trial;ModelChoice;UserChoice;ModelWasSyncUser;UserChoosedMaxChoice;;Option;Outcome;BlendedValue;base_level_activation;activation_noise;activation;retrieval_probability;EV_Safe;EV_Risky"]
            app.config[mturk_id +'outcome_risky_high'] = 10
            app.config[mturk_id +'outcome_risky_low'] = 0

            app.config[mturk_id +'agent'] = pyibl.Agent(f"BT_AB", default_utility=app.config['DEFAULT_UTILITY'],decay=app.config['DECAY'], noise=app.config['NOISE'], default_utility_populates=True)
            app.config[mturk_id +'agent'].details = True
            app.config[mturk_id +'agent'].reset()
            app.config[mturk_id +'agent'].populate('A', 1200)
            app.config[mturk_id +'agent'].populate('B', 1200)

            # Convert session data to JSON string
            #session_data_json = json.dumps(initial_session_data)

            #print("session_data_json=", session_data_json)

            # Set user_id cookie with session data
            response = make_response(redirect(url_for('task',mturk_id=mturk_id)))
            response.set_cookie('user_id', expires=expiration_time, httponly=True)

            return response
    else:
        return "No MTurk ID provided."
    
    return render_template('index.html', mturk_id=mturk_id, form=form)


@app.route('/task', methods=['GET', 'POST'])
def task():
    global totalRounds, totalTrials, button_names, user_id, agent

    mturk_id = request.args.get('mturk_id')  # Get the value of 'mturk_id' parameter from the URL

    form = ButtonFormTask(mturk_id=mturk_id)
    
    form.button1.label.text = app.config['button_names'][0]
    form.button2.label.text = app.config['button_names'][1]

    # Retrieve session data from the user_id cookie
    user_id_cookie = request.cookies.get('user_id')

    if app.config[mturk_id +'user_id'] == "":
        reset_and_redirect()

    # request.method == 'GET' or ('Referer' in request.headers and request.headers['Referer'] == request.url)
    if request.method == 'GET' and app.config[mturk_id +'participant_data'] != []:
        print("Getting in the GET")
        return reset_and_redirect()



    if request.method == 'POST' and form.validate_on_submit():
        button_clicked = app.config['button_names'][0] if form.button1.data else app.config['button_names'][1]
        button_side = 'Left' if button_clicked == app.config['button_names'][0] else 'Right'
        app.config[mturk_id +'participant_data'].append((app.config['mturk_id'], app.config[mturk_id +'user_id'], app.config[mturk_id +'ipaddress'], app.config[mturk_id +'condition'],
                                app.config[mturk_id +'currentRound'], app.config[mturk_id +'currentTrial'], button_clicked, button_side))

        runFitModel(button_clicked, 500, 10)

        app.config[mturk_id +'currentTrial'] += 1
        if app.config[mturk_id +'currentTrial'] > app.config['totalTrials']:
            app.config[mturk_id +'currentTrial'] = 1
            app.config[mturk_id +'currentRound'] += 1
            if app.config[mturk_id +'currentRound'] > app.config['totalRounds']:
                print("=== Rounds are over ===")
                print("=== Data send to store === ", app.config[mturk_id +'participant_data'])
                print("=== === ===")
                save_participant_dataCSV(app.config[mturk_id +'participant_data'])

                response = make_response(redirect(url_for('thank_you', mturk_id=mturk_id)))
                return response


        """         # Set user_id cookie with updated session data
        response = make_response(render_template('task.html', form=form, currentRound=app.config[mturk_id +'currentRound'], currentTrial=app.config[mturk_id +'currentTrial'],
                                                 totalRounds=app.config['totalRounds'], totalTrials=app.config['totalTrials'], button_names=app.config['button_names'],
                                                 random_query_param=random_query_param, user_id=app.config[mturk_id +'user_id'],
                                                 participant_data=app.config[mturk_id +'participant_data'], condition=app.config[mturk_id +'condition'], agent=app.config[mturk_id +'agent'], new_participantACC=app.config[mturk_id +'participantACC']))

        return response """

    return render_template('task.html', mturk_id=mturk_id, form=form, currentRound=app.config[mturk_id +'currentRound'], currentTrial=app.config[mturk_id +'currentTrial'],
                                                 totalRounds=app.config['totalRounds'], totalTrials=app.config['totalTrials'], button_names=app.config['button_names'],
                                                  user_id=app.config[mturk_id +'user_id'],
                                                 participant_data=app.config[mturk_id +'participant_data'], condition=app.config[mturk_id +'condition'], agent=app.config[mturk_id +'agent'], new_participantACC=app.config[mturk_id +'participantACC'])


@app.route('/thank-you')
def thank_you():
    # Clear the user_id cookie by setting its expiration time to a past value
    response = make_response(render_template('thank_you.html'))
    #response.set_cookie('user_id', '', expires=0)
    return response
  

def runFitModel(userChoice, userOutcomeStat, userOutcomeNonStat):
    
    mturk_id = app.config['mturk_id']

    if app.config[mturk_id +'trial'] < app.config['TRIALS']:
        if userChoice == 'A':
            outcome = userOutcomeStat
        else:
            outcome = userOutcomeNonStat

        # to mimic the behavior of the buttons with the options
        # sometimes risky being on the rigth button sometimes risky being on the left
        # A is Safe and B is Risky
        if app.config[mturk_id +'nonStationaryPos'] == "Right":
            choice = app.config[mturk_id +'agent'].choose(['A', 'B'])
        else:  # B
            choice = app.config[mturk_id +'agent'].choose(['B', 'A'])

        seeDetailsLastElement = app.config[mturk_id +'agent'].details[-1]

        if choice != userChoice:
            app.config[mturk_id +'agent'].respond(outcome, userChoice)
        else:
            app.config[mturk_id +'model_user_sync'][app.config[mturk_id +'trial']] += 1
            app.config[mturk_id +'agent'].respond(outcome)

        # Check Expected Value for each option and see if participant choosed the one with higer value or not
        ev_Safe = (500*0.5) + (0*0.5)
        ev_Risky = (app.config[mturk_id +'outcome_risky_high']*0.5) + (app.config[mturk_id +'outcome_risky_low']*0.5)

        if ev_Safe == ev_Risky:  # Safe and Risky hadthe higher expected value
            max_rate = 1  # regardless of the user choice, he is always maximizing
            app.config[mturk_id +'user_max_choice'][app.config[mturk_id +'trial']] += 1
        elif ev_Safe > ev_Risky:  # Safe was the higher expected value
            if userChoice == 'A':  # participant choose the safe option
                max_rate = 1
                app.config[mturk_id +'user_max_choice'][app.config[mturk_id +'trial']] += 1
            else:
                max_rate = 0
        else:  # Risky was the higher expected value
            if userChoice == 'B':  # participant choose the Risky option
                max_rate = 1
                app.config[mturk_id +'user_max_choice'][app.config[mturk_id +'trial']] += 1
            else:
                max_rate = 0

        if '_Dec' in app.config[mturk_id +'condition']:
            app.config[mturk_id +'outcome_risky_high'] -= 10
        elif '_Inc' in app.config[mturk_id +'condition']:
            app.config[mturk_id +'outcome_risky_high'] += 10

        for details in seeDetailsLastElement:
            op = details[f'BT_AB']
            bv = details['blended']
            for activation in details['activations']:
                opOut = activation['attributes'][0][1]  # gets utility
                bla = activation['base_level_activation']
                an = activation['activation_noise']
                a = activation['activation']
                rp = activation['retrieval_probability']
                app.config[mturk_id +'data'].append(f"{app.config['mturk_id']};{app.config[mturk_id +'user_id']};{app.config[mturk_id +'condition']};{app.config[mturk_id +'nonStationaryPos']};"
                                 f"{userOutcomeStat};{userOutcomeNonStat};{app.config[mturk_id +'trial']};{choice};{userChoice};"
                                 f"{app.config[mturk_id +'model_user_sync'][app.config[mturk_id +'trial']]};{max_rate};;{op};{opOut};{bv};{bla};{an};"
                                 f"{a};{rp};{ev_Safe};{ev_Risky}")

    if (app.config[mturk_id +'trial'] + 1) >= 10:
        # calculate ACC for the last 10 elements
        app.config[mturk_id +'participantACC'].append(calculateAverage(
            app.config[mturk_id +'model_user_sync'][((app.config[mturk_id +'trial'] + 1) - 10):(app.config[mturk_id +'trial'] + 1)]))

    app.config[mturk_id +'trial'] += 1

    if app.config[mturk_id +'trial'] == app.config['TRIALS']:
        saveDataToFile()

        user_Behavior = add_typeBehavior(calculatePlotMaximizingValues(app.config[mturk_id +'user_max_choice'], int(app.config['TRIALS']/2)))
        saveBehaviorToFile(app.config[mturk_id +'participantACC'], user_Behavior)

    #return app.config[mturk_id +'participantACC'], app.config[mturk_id +'agent']

def add_typeBehavior( data_max):
        if data_max[0] > 0.5 and data_max[1] > 0.5:
            data_max.append("Agile")
        elif data_max[0] > 0.5 and data_max[1] <= 0.5:
            data_max.append("Rigid")
        elif data_max[0] <= 0.5 and data_max[1] > 0.5:
            data_max.append("Fortunate")
        else:
            data_max.append("Clumsy")
        return data_max

def calculateAverage( dataAvg):
        average = np.mean(dataAvg)
        return average

def calculatePlotMaximizingValues(dataMaxValues, half):
    # Split the data into first half and second half
    first_half_data = np.array(dataMaxValues)[:half]
    second_half_data = np.array(dataMaxValues)[half:]

    # Calculate the mean in the first half
    first_half_means = np.mean(first_half_data)

    # Calculate the mean in the second half
    second_half_means = np.mean(second_half_data)

    print("Average of the first 50 elements:", first_half_means)
    print("Average of the last 50 elements:", second_half_means)

    merged_array = [first_half_means, second_half_means]

    return merged_array

def saveDataToFile():
    
    mturk_id = app.config['mturk_id']

    file_path = os.path.join(app.config['file_location'], app.config[mturk_id +'condition'])
    if not os.path.exists(file_path):
        os.makedirs(file_path)
        
    file_path = os.path.join(file_path, f"{app.config[mturk_id +'condition']}.csv")

	# Split the header and data rows
    header = app.config[mturk_id +'data'][0].split(';')
    rows = [row.split(';') for row in app.config[mturk_id +'data'][1:]]

	# Create a DataFrame from the rows with the header
    df = pd.DataFrame(rows, columns=header)
    
    if not os.path.exists(file_path):
		# If the file doesn't exist, write DataFrame with header
        df.to_csv(file_path)
    else:
		# If the file exists, append DataFrame without writing header
        df.to_csv(file_path, mode='a', header=False)

def saveBehaviorToFile(accUser, behaviorUser):

    mturk_id = app.config['mturk_id']

    acc_headers = [f"Acc_{i}" for i in range(10, app.config['TRIALS']+1)]

    data_dict = {
		"MturkID": app.config['mturk_id'],
		"ParticipantID": app.config[mturk_id +'user_id'],
		"Condition": app.config[mturk_id +'condition'],
		**{acc_header: acc for acc_header, acc in zip(acc_headers, accUser)},
		"UserMaxRate_beforeHalf": behaviorUser[0],
		"UserMaxRate_afterHalf": behaviorUser[1],
		"UserTypeBehavior": behaviorUser[2]
	}

    print(data_dict)

    df = pd.DataFrame(data_dict, index=[0])
    file_path = os.path.join(app.config[mturk_id +'file_location'], app.config[mturk_id +'condition'], f"_usersAccMaxRateBehavior.csv")
    if not os.path.exists(file_path):
		# If the file doesn't exist, write DataFrame with header
        df.to_csv(file_path, index=False)
    else:
		# If the file exists, append DataFrame without writing header
        df.to_csv(file_path, mode='a', header=False, index=False)


if __name__ == '__main__':
    app.run(debug=True)
