from flask import Flask, render_template, request, redirect, url_for, make_response, session
from flask_session import Session
from forms import ButtonFormHome, ButtonFormTask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import and_, func, inspect
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm.exc import NoResultFound
from database import db, UserDetails_Model, UserACC_Model, IBLdata_Model,UserBehavior_Model,DynamicThreshold_Model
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
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///BinaryTaskMaria.db'  # Change this to your desired database URI
db.init_app(app)

with app.app_context():
    db.create_all()

app.config['SECRET_KEY'] = os.urandom(32)

app.config['SESSION_TYPE'] = 'filesystem'  # Use file-based session storage
app.config['SESSION_PERMANENT'] = False   # Sessions expire when the browser is closed

Session(app)

NOISE = 0.25
DECAY = 0.5
DEFAULT_UTILITY = 30    
TRIALS = 20     
totalRounds = 4
totalTrials = 5


button_names = ['A', 'B']

script_dir = os.path.dirname(os.path.abspath(__file__))
#file_location = os.path.join(script_dir, "GameFiles")

""" if not os.path.exists(file_location):
    os.makedirs(file_location) """


def generate_user_id():
    user_id = str(uuid.uuid4())
    user_id = user_id.replace('-', '')  # Remove dashes from UUID
    # Return the first 6 characters of the UUID as string
    return str(user_id[:6])


""" def is_unique(user_id, existing_ids):
    return user_id not in existing_ids


 def get_existing_ids():
    if not os.path.exists('GameFiles'):
        os.makedirs('GameFiles')

    file_path = os.path.abspath(os.path.join('GameFiles', 'user_ids.txt'))

    with open(file_path, 'a+', os.O_CREAT | os.O_RDWR) as file:
        existing_ids = file.read().splitlines()
    return existing_ids"""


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


@app.route('/', methods=['GET', 'POST'])
@app.route('/home', methods=['GET', 'POST'])
def home():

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

                add_new_user_details(datetime_value, mturk_id, user_id, ipaddress, condition, button_names, nonStationaryPos, outcome_risky_high, 
                                     trialModel, currentRound, currentTrial, att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, time_att)


                app.config[mturk_id +'agent'] = pyibl.Agent(f"BT_AB", default_utility=DEFAULT_UTILITY,decay=DECAY, noise=NOISE, default_utility_populates=True)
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
        return render_template('no_mturk.html')
    
    return render_template('index.html', mturk_id=mturk_id, form=form)


@app.route('/task', methods=['GET', 'POST'])
def task():
    global totalRounds, totalTrials#, button_names, user_id, agent

    mturk_id = request.args.get('mturk_id')  # Get the value of 'mturk_id' parameter from the URL

    user_id, ipaddress, condition, button_names, dynamicOutcome, trialModel, current_round, current_trial, att1T, att1O, att1C, att2T, att2O, att2C, timeOFAttentionCheck = get_user_details(mturk_id)
    if user_id is not None:
        print(f"Participant ID: {user_id}")
        print(f"IpAddress: {ipaddress}")
        print(f"Condition: {condition}")
        print(f"Button Names: {button_names}")
        print(f"dynamicOutcome: {dynamicOutcome}")
        print(f"Current Round: {current_round}")
        print(f"Current Trial: {current_trial}")
        print(f"trialModel: {trialModel}")

        print(f"att1Trial: {att1T}")
        print(f"att1Option: {att1O}")
        print(f"att1Choice: {att1C}")
        print(f"att2Trial: {att2T}")
        print(f"att2Option: {att2O}")
        print(f"att2Choice: {att2C}")
        print(f"timeOFAttentionCheck: {timeOFAttentionCheck}")

        
        participant_data = []
        acc_value = []
        userOutcome = None
        notuserChoice = None
        notuserOutcome = None
        proportion = None
        bestproportion = None
        notbestproportion = None

        """ if trialModel > 9:# model trials start in 0
            proportion, bestproportion, notbestproportion = getProportionLastOptions(mturk_id, trialModel-1) # analyse the last 10 elements 
            dynamicThreshold = getUserModelThreshold(mturk_id, trialModel-1) """
            
    form = ButtonFormTask(mturk_id=mturk_id)
    
    form.button1.label.text = button_names[0]
    form.button2.label.text = button_names[1]

    """     # Set the value of the dynamic_text field
    if bestproportion is not None:
        if 'NUPIBL_' in condition: 
             acc_value = get_acc(mturk_id, trialModel - 1, "Participant")
        else:
            acc_value = get_acc(mturk_id, trialModel - 1, "Model")
            
        if acc_value <= dynamicThreshold:
            print(f"\nAccuracy for {mturk_id}, Trial {trialModel-1}: {acc_value}")
            form.dynamic_text_Cue.data = f"<p>Option <b>{bestproportion}</b> was better than option <b>{notbestproportion}</b> {proportion} times in the last trials.</p>"
        else:
            print(f"\nNo Acc found for {mturk_id}, Trial {trialModel-1}")
    else:
        form.dynamic_text_Cue.data = "" """
    
    if trialModel == 0:
        form.dynamic_text_Feedback.data = ""
        form.dynamic_text_Cue.data = ""

    if timeOFAttentionCheck == False:
        form.question.data = "Please pick one of the buttons below."
    
    # Retrieve session data from the user_id cookie
    user_id_cookie = request.cookies.get('user_id')

    #if app.config[mturk_id +'user_id'] == "":
    #    reset_and_redirect()

    # request.method == 'GET' or ('Referer' in request.headers and request.headers['Referer'] == request.url)
    if request.method == 'GET' and user_id is None:
        print("Getting in the GET")
        return reset_and_redirect()



    if request.method == 'POST' and form.validate_on_submit():
        button_clicked = button_names[0] if form.button1.data else button_names[1]
        button_side = 'Left' if button_clicked == button_names[0] else 'Right'

        if timeOFAttentionCheck == False:

            participant_data.append((mturk_id, user_id, ipaddress, condition, current_round, current_trial, button_clicked, button_side))
            probStat = random.random()
            probNonStat = random.random()

            outcomeStat = 0 if probStat <= 0.5 else 500
            outcomeNonStat = 0 if probNonStat <= 0.5 else dynamicOutcome

            userOutcome = outcomeStat if button_clicked == 'A' else outcomeNonStat
            notuserChoice = 'B' if button_clicked == 'A' else 'A'
            notuserOutcome = outcomeNonStat if button_clicked == 'A' else outcomeStat

            form.dynamic_text_Feedback.data = f"<p>Your choice was: <b>{button_clicked}</b> and the outcome of your choice was: <b>{userOutcome}</b></p><p>The choice you didn't pick was: <b>{notuserChoice}</b> and its outcome was: <b>{notuserOutcome}</b></p>"


            runFitModel(mturk_id, button_clicked, outcomeStat, outcomeNonStat, probStat, probNonStat)

            if trialModel > 9:# model trials start in 0
                proportion, bestproportion, notbestproportion = getProportionLastOptions(mturk_id, trialModel-1) # analyse the last 10 elements 
                dynamicThreshold = getUserModelThreshold(mturk_id, trialModel-1)

            # Set the value of the dynamic_text field
            if bestproportion is not None:
                if 'NUPIBL_' in condition: 
                    acc_value = get_acc(mturk_id, trialModel - 1, "Participant")
                else:
                    acc_value = get_acc(mturk_id, trialModel - 1, "Model")
                    
                if acc_value <= dynamicThreshold:
                    print(f"\nAccuracy for {mturk_id}, Trial {trialModel-1}: {acc_value}")
                    form.dynamic_text_Cue.data = f"<p>Option <b>{bestproportion}</b> was better than option <b>{notbestproportion}</b> {proportion} times in the last trials.</p>"
                else:
                    print(f"\nAcc above threshold {acc_value}")
                    form.dynamic_text_Cue.data = ""
            else:
                form.dynamic_text_Cue.data = ""

            if trialModel + 1 == att1T and att1C is None:
                update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=True)
                form.question.data = f"<span style='color: red;'>This is an attention check question, please select option <b>{att1O}</b>.</span>"
                form.dynamic_text_Cue.data = ""
                form.dynamic_text_Feedback.data = ""
            elif trialModel + 1 == att2T and att2C is None:
                update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=True)
                form.question.data = f"<span style='color: red;'>This is an attention check question, please select option <b>{att2O}</b>.</span>"
                form.dynamic_text_Cue.data = ""
                form.dynamic_text_Feedback.data = ""

            current_trial += 1
            if current_trial > totalTrials:
                current_trial = 1
                current_round += 1
                if current_round > totalRounds:
                    print("=== Rounds are over ===")
                    #save_participant_dataCSV(app.config[mturk_id +'participant_data'])
                    response = make_response(redirect(url_for('thank_you', mturk_id=mturk_id)))
                    return response

            update_current_round_and_trial(mturk_id, current_round, current_trial)

        elif trialModel == att1T and timeOFAttentionCheck:
            update_attentionCheck(mturk_id, 1, button_clicked)
            update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=False)
            form.dynamic_text_Feedback.data = ""
            
            if trialModel > 9:# model trials start in 0
                proportion, bestproportion, notbestproportion = getProportionLastOptions(mturk_id, trialModel-1) # analyse the last 10 elements 
                dynamicThreshold = getUserModelThreshold(mturk_id, trialModel-1)

            # Set the value of the dynamic_text field
            if bestproportion is not None:
                if 'NUPIBL_' in condition: 
                    acc_value = get_acc(mturk_id, trialModel - 1, "Participant")
                else:
                    acc_value = get_acc(mturk_id, trialModel - 1, "Model")
                    
                if acc_value <= dynamicThreshold:
                    print(f"\nAccuracy for {mturk_id}, Trial {trialModel-1}: {acc_value}")
                    form.dynamic_text_Cue.data = f"<p>Option <b>{bestproportion}</b> was better than option <b>{notbestproportion}</b> {proportion} times in the last trials.</p>"
                else:
                    print(f"\nAcc above threshold {acc_value}")
                    form.dynamic_text_Cue.data = ""
            else:
                form.dynamic_text_Cue.data = ""

            form.question.data = "Please pick one of the buttons below."
        elif trialModel == att2T and timeOFAttentionCheck:
            update_attentionCheck(mturk_id, 2, button_clicked)
            update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=False)
            form.dynamic_text_Feedback.data = ""
           
            if trialModel > 9:# model trials start in 0
                    proportion, bestproportion, notbestproportion = getProportionLastOptions(mturk_id, trialModel-1) # analyse the last 10 elements 
                    dynamicThreshold = getUserModelThreshold(mturk_id, trialModel-1)

            if bestproportion is not None:
                if 'NUPIBL_' in condition: 
                    acc_value = get_acc(mturk_id, trialModel - 1, "Participant")
                else:
                    acc_value = get_acc(mturk_id, trialModel - 1, "Model")
                        
                if acc_value <= dynamicThreshold:
                    print(f"\nAccuracy for {mturk_id}, Trial {trialModel-1}: {acc_value}")
                    form.dynamic_text_Cue.data = f"<p>Option <b>{bestproportion}</b> was better than option <b>{notbestproportion}</b> {proportion} times in the last trials.</p>"
                else:
                    print(f"\nAcc above threshold {acc_value}")
                    form.dynamic_text_Cue.data = ""
            else:
                form.dynamic_text_Cue.data = ""

            form.question.data = "Please pick one of the buttons below."
            if att1C != att1O and button_clicked != att2O:
                save_all_data_to_files(mturk_id, "excluded")
                response = make_response(redirect(url_for('attention_check_failed', mturk_id=mturk_id)))
                return response

    return render_template('task.html', mturk_id=mturk_id, form=form, currentRound=current_round, currentTrial=current_trial,
                                                totalRounds=totalRounds, totalTrials=totalTrials, button_names=button_names,
                                                user_id=user_id, participant_data=participant_data,
                                                condition=condition, agent=app.config[mturk_id +'agent'], new_ModelACC=acc_value)


@app.route('/thank-you')
def thank_you():
    # Clear the user_id cookie by setting its expiration time to a past value
    response = make_response(render_template('thank_you.html'))
    #response.set_cookie('user_id', '', expires=0)
    return response

@app.route('/attention_check_failed')
def attention_check_failed():
    response = make_response(render_template('attention_check_failed.html'))
    #response.set_cookie('user_id', '', expires=0)
    return response
  

def runFitModel(mturk_id, userChoice, userOutcomeStat, userOutcomeNonStat,probStat, probNonStat):

    user_detail_instance = UserDetails_Model.query.filter_by(mturkID=mturk_id).first()
    if user_detail_instance:
        trial_number = user_detail_instance.trialModel
        nonStationaryPos = user_detail_instance.nonStationaryPosition
        #mturk_id = user_detail_instance.mturkID
        outcome_risky_high = user_detail_instance.outcome_risky_high
        condition = user_detail_instance.condition
        #print(f"The trial number for {mturk_id} is: {trial_number} and is nonStationaryPos is: {nonStationaryPos}")


    else:
        print("User not found.")

    if trial_number < TRIALS:
        if userChoice == 'A':
            outcome = userOutcomeStat
        else:
            outcome = userOutcomeNonStat

        # to mimic the behavior of the buttons with the options
        # sometimes risky being on the rigth button sometimes risky being on the left
        # A is Safe and B is Risky
        if nonStationaryPos == "Right":
            choice = app.config[mturk_id +'agent'].choose(['A', 'B'])
        else:  # B
            choice = app.config[mturk_id +'agent'].choose(['B', 'A'])

        seeDetailsLastElement = app.config[mturk_id +'agent'].details[-1]

        if choice != userChoice:
            modelWasSyncUser = 0
            app.config[mturk_id +'agent'].respond(outcome, userChoice)
        else:
            modelWasSyncUser = 1
            app.config[mturk_id +'agent'].respond(outcome)

        # Check Expected Value for each option and see if participant choosed the one with higer value or not
        ev_Safe = (500*0.5) + (0*0.5)
        ev_Risky = (outcome_risky_high*0.5) + (0*0.5)

        if ev_Safe == ev_Risky:  # Safe and Risky hadthe higher expected value
            max_rate = 1  # regardless of the user choice, he is always maximizing
        elif ev_Safe > ev_Risky:  # Safe was the higher expected value
            if userChoice == 'A':  # participant choose the safe option
                max_rate = 1
            else:
                max_rate = 0
        else:  # Risky was the higher expected value
            if userChoice == 'B':  # participant choose the Risky option
                max_rate = 1
            else:
                max_rate = 0

        if '_DCD_' in condition:
            outcome_risky_high -= 10
        elif '_DCI_' in condition:
            outcome_risky_high += 10

        

        for details in seeDetailsLastElement:
            op = details[f'BT_AB']
            bv = details['blended']
            for activation in details['activations']:
                opOut = activation['attributes'][0][1]  # gets utility
                bla = activation['base_level_activation']
                an = activation['activation_noise']
                a = activation['activation']
                rp = activation['retrieval_probability']
                """ app.config[mturk_id +'data'].append(f"{app.config['mturk_id']};{app.config[mturk_id +'user_id']};{app.config[mturk_id +'condition']};{app.config[mturk_id +'nonStationaryPos']};"
                                 f"{userOutcomeStat};{userOutcomeNonStat};{app.config[mturk_id +'trial']};{choice};{userChoice};"
                                 f"{app.config[mturk_id +'model_user_sync'][app.config[mturk_id +'trial']]};{max_rate};;{op};{opOut};{bv};{bla};{an};"
                                 f"{a};{rp};{ev_Safe};{ev_Risky}") """
                saveIBLdata(mturk_id, userOutcomeStat, userOutcomeNonStat, probStat, probNonStat,
            trial_number, choice, userChoice, modelWasSyncUser, max_rate, op, opOut, bv,
            bla, an, a, rp, ev_Safe, ev_Risky, None)

        modelACC, participantACC, modelSTD, participantSTD = calculateACC(trial_number, mturk_id)
        
        if modelACC is not None:
            saveModelAcc(mturk_id, trial_number, modelACC)

        if participantACC is not None:
            saveUserACC(mturk_id, trial_number, participantACC)
   
            if 'NUPIBL_' in condition: 
                if '_PDF_' in condition:
                    saveUserModelThreshold(mturk_id, trial_number, participantACC, participantSTD, 0.6)
                else:# _PDD_ condition
                    saveUserModelThreshold(mturk_id, trial_number, participantACC, participantSTD, (0.6 + participantSTD))
            else:# UPIBL_ condition
                if '_PDF_' in condition:
                    saveUserModelThreshold(mturk_id, trial_number, modelACC, modelSTD, 0.6)
                else:
                    saveUserModelThreshold(mturk_id, trial_number, modelACC, modelSTD, (0.6 + modelSTD))


    trial_number += 1
    update_trial_RiskyOutcome_for_mturkID(mturk_id, trial_number, outcome_risky_high)

    if trial_number == TRIALS:
        #saveDataToFile()

        user_max_choice = getUserMaxChoices(mturk_id)

        user_Behavior = add_typeBehavior(calculatePlotMaximizingValues(user_max_choice, int(trial_number/2)))
        saveBehavior(mturk_id, user_Behavior)

        save_all_data_to_files(mturk_id, "")


        #saveBehaviorToFile(app.config[mturk_id +'participantACC'], user_Behavior)

    #return app.config[mturk_id +'participantACC'], app.config[mturk_id +'agent']

def getUserMaxChoices(mturk_id):
    
    user_max_choices = []
    unique_trial_user_max_choices = {}

    # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
    user_max_choices_values = db.session.query(IBLdata_Model.trial, IBLdata_Model.userChoosedMaxChoice).filter(IBLdata_Model.mturkID == mturk_id).order_by(IBLdata_Model.trial).all()


    # Process the retrieved instances
    for trial, user_max in user_max_choices_values:
        if trial not in unique_trial_user_max_choices:
            unique_trial_user_max_choices[trial] = user_max
            user_max_choices.append(user_max)
            #print(f"Mturk ID: {mturk_id}, Trial: {trial}, User Max Choices: {user_max_choices}")
    
    return user_max_choices


def getProportionLastOptions(mturk_id, trial_number):

    start_trial = trial_number - 9
    end_trial = trial_number
    user_choices = []
    unique_trial = {}
    lastEV_S = None
    lastEV_R = None

    # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
    user_choices_values = db.session.query(IBLdata_Model.trial, IBLdata_Model.userChoice, IBLdata_Model.eV_Safe, IBLdata_Model.eV_Risky).filter(and_(IBLdata_Model.mturkID == mturk_id, IBLdata_Model.trial >= start_trial, IBLdata_Model.trial <= end_trial)).order_by(IBLdata_Model.trial).all()

    # Process the retrieved instances
    for trial, user_max, ev_s, ev_r in user_choices_values:
        if trial not in unique_trial:
            unique_trial[trial] = user_max
            user_choices.append(user_max)
            lastEV_S = ev_s
            lastEV_R = ev_r
            #print(f"Mturk ID: {mturk_id}, Trial: {trial}, User Choices: {user_choices}")

    if lastEV_S >= lastEV_R:
        count = 10 - user_choices.count('A')
        bestproportion = 'A'
        notbestproportion='B'
    else:
        count = 10 - user_choices.count('B')
        bestproportion = 'B'
        notbestproportion='A'

    return f"{count}/10", bestproportion, notbestproportion


def saveModelAcc(mturk_id, trial, modelACC):

    iblData_instances = IBLdata_Model.query.filter(and_(IBLdata_Model.mturkID == mturk_id, IBLdata_Model.trial == trial)).all()

    if iblData_instances:
        try:
            for element in iblData_instances:
                element.modelAcc = modelACC
            
            db.session.commit()  # Commit the change to the database
            print("Model ACC updated successfully!")
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            print(f"Error updating model ACC: {str(e)}")
    else:
        print(f"No data found with mturkID: {mturk_id} and trial: {trial}")

def update_trial_RiskyOutcome_for_mturkID(mturk_id, new_trial_number, outcome_risky_high):
    # Retrieve the UserDetails_Model instance for the given mturkID
    user_detail_instance = UserDetails_Model.query.filter_by(mturkID=mturk_id).first()

    if user_detail_instance:
        # Update the trial attribute with the new trial number
        user_detail_instance.trialModel = new_trial_number
        user_detail_instance.outcome_risky_high = outcome_risky_high

        try:
            db.session.commit()  # Commit the change to the database
            print("Trial number updated successfully!")
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            print(f"Error updating trial number: {str(e)}")
    else:
        print(f"No user found with mturkID: {mturk_id}")
        
def calculateACC(trial_number, mturk_id):
    if trial_number >= 9: ## trial number starts in zero
        # calculate ACC for the last 10 elements
        
        start_trial = trial_number - 9
        end_trial = trial_number 
        modelWasSyncUser = []
        userMaximized = []
        unique_trial = {}

        
        # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
        modelParticipant_values = db.session.query(IBLdata_Model.trial, IBLdata_Model.modelWasSyncUser, IBLdata_Model.userChoosedMaxChoice).filter(and_(IBLdata_Model.mturkID == mturk_id, IBLdata_Model.trial >= start_trial, IBLdata_Model.trial <= end_trial)).order_by(IBLdata_Model.trial).all()

        # Process the retrieved instances
        for trial, model_Sync, user_Max in modelParticipant_values:

            if trial not in unique_trial:
                unique_trial[trial] = model_Sync
                modelWasSyncUser.append(model_Sync)
                userMaximized.append(user_Max)
                print(f"Mturk ID: {mturk_id}, Trial: {trial}, Model was Sync with user: {model_Sync}, Participant Maximixed:{user_Max}")

        return np.mean(modelWasSyncUser), np.mean(userMaximized), np.std(modelWasSyncUser), np.std(userMaximized)
    else:
        return None, None, None, None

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

""" def calculateAverage( dataAvg):
        average = np.mean(dataAvg)
        return average """

def calculatePlotMaximizingValues(dataMaxValues, half):
    # Split the data into first half and second half
    first_half_data = np.array(dataMaxValues)[:half]
    second_half_data = np.array(dataMaxValues)[half:]

    # Calculate the mean in the first half
    first_half_means = np.mean(first_half_data)

    # Calculate the mean in the second half
    second_half_means = np.mean(second_half_data)

    print(f"Average of the first {half} elements: {first_half_means}")
    print(f"Average of the last {half} elements: {second_half_means}")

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

def saveIBLdata(MturkID, StatOutcome, NonStatOutcome, ProbStat,ProbNonStat,
                Trial, ModelChoice, UserChoice, ModelWasSyncUser, UserChoosedMaxChoice,
                Option, Outcome, BlendedValue, base_level_activation, activation_noise,
                activation, retrieval_probability, EV_Safe, EV_Risky, model_acc):
    with app.app_context():
        new_element = IBLdata_Model(
            MturkID=MturkID,
            StatOutcome=StatOutcome,
            NonStatOutcome=NonStatOutcome,
            ProbStat=ProbStat,
            ProbNonStat=ProbNonStat,
            Trial=Trial,
            ModelChoice=ModelChoice,
            UserChoice=UserChoice,
            ModelWasSyncUser=ModelWasSyncUser,
            UserChoosedMaxChoice=UserChoosedMaxChoice,
            Option=Option,
            Outcome=Outcome,
            BlendedValue=BlendedValue,
            base_level_activation=base_level_activation,
            activation_noise=activation_noise,
            activation=activation,
            retrieval_probability=retrieval_probability,
            EV_Safe=EV_Safe,
            EV_Risky=EV_Risky, 
            ModelAcc=model_acc
        )
        try:
            db.session.add(new_element)
            db.session.commit()
            inserted_data = new_element  # The data that was inserted
            success_message = 'Data inserted successfully!'
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            inserted_data = None
            success_message = f'Error: {str(e)}'

        #print(success_message)

def saveUserACC(MturkID, Trial, participantACC):
    with app.app_context():
        new_element = UserACC_Model(
            MturkID=MturkID,
            trial=Trial,
            userAcc=participantACC
        )
        try:
            db.session.add(new_element)
            db.session.commit()
            inserted_data = new_element  # The data that was inserted
            success_message = 'Data inserted successfully!'
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            inserted_data = None
            success_message = f'Error: {str(e)}'

        #print(success_message)

def saveBehavior(mturkid, userbehavior):
    try:
        # Create a new UserBehavior_Model instance
        new_behavior = UserBehavior_Model(
            mturkID=mturkid,
            max_before=userbehavior[0],
            max_after=userbehavior[1],
            type_behavior=userbehavior[2]
        )

        db.session.add(new_behavior)
        db.session.commit()

        print("New behavior added successfully!")
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback the transaction in case of an error
        print(f"Error adding new behavior: {str(e)}")


def add_new_user_details(datetime_value, mturk_id, participant_id, ip_address, condition, button_names, non_stationary_position, outcome_risky_high, trialModel, currentRound, currentTrial, att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, time_att):
    try:
        # Create a new UserDetails_Model instance
        new_user = UserDetails_Model(
            Datetime=datetime_value,
            MturkID=mturk_id,
            ParticipantID=participant_id,
            IpAddress=ip_address,
            Condition=condition,
            Button_names=','.join(button_names),
            NonStationaryPosition=non_stationary_position,
            Outcome_risky_high=outcome_risky_high,
            TrialModel=trialModel,
            CurrentRound=currentRound,
            CurrentTrial=currentTrial,
            Att1_trial= att1_trial,
            Att1_option = att1_option,
            Att1_choice = att1_choice,
            Att2_trial= att2_trial,
            Att2_option = att2_option,
            Att2_choice = att2_choice, 
            Time_att=time_att
        )

        # Add the instance to the database session
        db.session.add(new_user)

        # Commit the session to persist the changes
        db.session.commit()

        print("New user details added successfully!")
    except SQLAlchemyError as e:
        db.session.rollback()  # Rollback the transaction in case of an error
        print(f"Error adding new user details: {str(e)}")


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

def update_current_round_and_trial(mturk_id, current_round, current_trial):
    try:
        user = UserDetails_Model.query.filter_by(mturkID=mturk_id).first()
        if user:
            user.currentRound = current_round
            user.currentTrial = current_trial
            db.session.commit()
            print(f"Updated current round and trial for {mturk_id}")
        else:
            print(f"User with MturkID {mturk_id} not found.")
    except Exception as e:
        db.session.rollback()
        print(f"Error updating current round and trial: {e}")

def get_user_details(mturk_id):
    try:
        user = UserDetails_Model.query.filter_by(mturkID=mturk_id).first()
        if user:
            participant_id = user.participantID
            ipaddress = user.ipAddress
            condition = user.condition
            button_names = user.button_names.split(',') if user.button_names else []
            dynamicOutcome = user.outcome_risky_high
            trialModel = user.trialModel
            current_round = user.currentRound
            current_trial = user.currentTrial
            att1_trial = user.att1_trial
            att1_option = user.att1_option
            att1_choice= user.att1_choice
            att2_trial = user.att2_trial
            att2_option = user.att2_option
            att2_choice= user.att2_choice
            timeOFAttentionCheck = user.time_att_questions

            return participant_id, ipaddress, condition, button_names, dynamicOutcome, trialModel, current_round, current_trial, att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, timeOFAttentionCheck
        else:
            print(f"User with MturkID {mturk_id} not found.")
            return None, None, None, None, None, None, None, None, None, None, None, None, None, None, None
    except Exception as e:
        print(f"Error retrieving user details: {e}")
        return None, None, None, None, None, None, None, None, None, None, None, None, None, None, None


def get_acc(mturk_id, trial, table):
    try:
        if table == "Model":
            acc = IBLdata_Model.query.filter_by(mturkID=mturk_id, trial=trial).first()
            return acc.modelAcc
        else:
            acc = UserACC_Model.query.filter_by(mturkID=mturk_id, trial=trial).first()
            return acc.userAcc
    except Exception as e:
        print(f"Error retrieving modelAcc: {e}")
        return None
    
def save_all_data_to_files(mturk_id, excluded):
    try:
        user_details = UserDetails_Model.query.filter_by(mturkID=mturk_id).all()
        """  user_acc = UserACC.query.filter_by(MturkID=mturk_id).all()
        ibl_data = IBLdata_Model.query.filter_by(mturkID=mturk_id).all()
        behavior_data = UserBehavior_Model.query.filter_by(mturkID=mturk_id).all() """
        user_acc = db.session.query(UserACC_Model, UserDetails_Model.condition, UserDetails_Model.participantID).\
        join(UserDetails_Model, UserACC_Model.mturkID == UserDetails_Model.mturkID).\
        filter(UserACC_Model.mturkID == mturk_id).all()
        
        ibl_data = db.session.query(IBLdata_Model, UserDetails_Model.condition, UserDetails_Model.participantID).\
        join(UserDetails_Model, IBLdata_Model.mturkID == UserDetails_Model.mturkID).\
        filter(IBLdata_Model.mturkID == mturk_id).all()
        
        behavior_data = db.session.query(UserBehavior_Model, UserDetails_Model.condition, UserDetails_Model.participantID).\
        join(UserDetails_Model, UserBehavior_Model.mturkID == UserDetails_Model.mturkID).\
        filter(UserBehavior_Model.mturkID == mturk_id).all()

        threshold_data = db.session.query(DynamicThreshold_Model, UserDetails_Model.condition, UserDetails_Model.participantID).\
        join(UserDetails_Model, DynamicThreshold_Model.mturkID == UserDetails_Model.mturkID).\
        filter(DynamicThreshold_Model.mturkID == mturk_id).all()

        

        parent_folder = "GameData"
        os.makedirs(parent_folder, exist_ok=True)  # Create the GameData parent folder

        if excluded == "excluded":
            parent_folder_condition = os.path.join(parent_folder, "ExcludedParticipants")
        else:
            parent_folder_condition = os.path.join(parent_folder, user_details[0].condition)
        
        os.makedirs(parent_folder_condition, exist_ok=True)

        data_folders = ["User_Details", "User_Acc", "IBL_Data", "User_Behavior", "Dynamic_Threshold"]

        for folder in data_folders:
            folder_path = os.path.join(parent_folder_condition, folder)
            os.makedirs(folder_path, exist_ok=True)

        with open(f"{parent_folder_condition}/User_Details/{mturk_id}_user_details.csv", "w", newline='') as fileUser:
            writer = csv.writer(fileUser)
            model_fields = inspect(UserDetails_Model).columns.keys()
            writer.writerow(model_fields)  # Write headers
            for data_entry in user_details:
                row = [getattr(data_entry, field) for field in model_fields]
                writer.writerow(row)
        
        writeOnFile(f"{parent_folder_condition}/User_Acc/{mturk_id}_user_acc.csv", UserACC_Model.__table__.columns, user_acc)
        writeOnFile(f"{parent_folder_condition}/IBL_Data/{mturk_id}_ibl_data.csv", IBLdata_Model.__table__.columns, ibl_data)
        writeOnFile(f"{parent_folder_condition}/User_Behavior/{mturk_id}_user_behavior_data.csv", UserBehavior_Model.__table__.columns, behavior_data)
        writeOnFile(f"{parent_folder_condition}/Dynamic_Threshold/{mturk_id}_threshold_data.csv", DynamicThreshold_Model.__table__.columns, threshold_data)

        
        print(f"\nAll data saved to CSV files for {mturk_id}")
    except Exception as e:
        print(f"Error saving data: {e}")

def writeOnFile(path, table, data):
    try:
        with open(path, "w", newline='') as file:
                writer = csv.writer(file)
                model_fields = [column.key for column in table if column.key not in ['mturkID', 'id']]
                writer.writerow(['participantID', 'condition'] + model_fields)  # Write headers
                for data_entry, condition, participantID in data:
                    row = [participantID, condition] + [getattr(data_entry, field) for field in model_fields]
                    writer.writerow(row)
    except Exception as e:
        print(f"Error saving data: {e}")

def getUserModelThreshold(mturk_id, trial):
    try:
        thresold_value = DynamicThreshold_Model.query.filter_by(mturkID=mturk_id, trial=trial).first()
        print(f"thresold_value = {thresold_value.threshold}")
    except Exception as e:
        print(f"Error saving data: {e}")
    
    return thresold_value.threshold

def saveUserModelThreshold(mturk_id, trial, acc, acc_std, threshold):
    with app.app_context():
        new_element = DynamicThreshold_Model(
            MturkID=mturk_id, 
            trial=trial, 
            Acc=acc, 
            Acc_Std=acc_std,
            threshold=threshold)
        
        try:
            db.session.add(new_element)
            db.session.commit()
            inserted_data = new_element  # The data that was inserted
            success_message = 'Data inserted successfully!'
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            inserted_data = None
            success_message = f'Error: {str(e)}'

        #print(success_message)

            
def update_attentionCheck(mturk_id, questiontoUpdate, userchoice):
    try:
        user = UserDetails_Model.query.filter_by(mturkID=mturk_id).first()
        if user:
            if questiontoUpdate == 1:
                user.att1_choice = userchoice
            else:
                user.att2_choice = userchoice
            db.session.commit()
            print(f"Updated user choice for attention check question {mturk_id}")
        else:
            print(f"User with MturkID {mturk_id} not found.")
    except Exception as e:
        db.session.rollback()
        print(f"Error user choice for attention check question: {e}")

def  update_TimeAttentionCheck(mturk_id, timeOFAttentionCheck):
    try:
        user = UserDetails_Model.query.filter_by(mturkID=mturk_id).first()
        if user:
            user.time_att_questions = timeOFAttentionCheck
            db.session.commit()
            print(f"Updated time of attention check question {mturk_id}")
        else:
            print(f"User with MturkID {mturk_id} not found.")
    except Exception as e:
        db.session.rollback()
        print(f"Error time of attention check question: {e}")

if __name__ == '__main__':
    app.run(debug=True)
