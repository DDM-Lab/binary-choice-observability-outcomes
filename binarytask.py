from flask import Blueprint, render_template, request, redirect, url_for, make_response, session
from forms import ButtonFormHome, ButtonFormTask
from sqlalchemy import and_, func, inspect
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm.exc import NoResultFound
from database import UserDetails_Model, UserData_Model, IBLdata_Model,DynamicThreshold_Model
from datetime import datetime, timedelta
from ibl_model import IBL_Model
import csv
import os
import random
import uuid
import pandas as pd

from app import db

home_bp = Blueprint('home', __name__)
task_bp = Blueprint('task', __name__)
attention_failed_bp = Blueprint('attention_failed', __name__)
thank_you_bp = Blueprint('thank_you', __name__)


NOISE = 0.25
DECAY = 0.5
DEFAULT_UTILITY = 30    
TRIALS = 100     
totalRounds = 5
totalTrials = 20

button_names = ['A', 'B']

script_dir = os.path.dirname(os.path.abspath(__file__))

participants_pool ={}


@home_bp.route('/', defaults={'mturk_id': None}, methods=['GET', 'POST'])
@home_bp.route('/<mturk_id>', methods=['GET', 'POST'])
@home_bp.route('/home/<mturk_id>', methods=['GET', 'POST'])
def home(mturk_id=None):
    global states
    #mturk_id = request.args.get('mturk_id')  # Get the value of 'mturk_id' parameter from the URL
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

                available_conditions = ['UPIBL_DCI_PDF_IC_FF', 'NUPIBL_DCI_PDF_IC_FF', 'UPIBL_DCI_PDF_IC_FP', 'NUPIBL_DCI_PDF_IC_FP']  # List of available conditions
                condition = choose_balanced_condition(available_conditions)
                if condition is None:
                    print("No suitable condition found.")
                else:
                    print(f"Chosen condition: {condition}")


                currentRound = 1
                currentTrial = 1

                nonStationaryPos = 'Left' if 'B' == button_names[0] else 'Right'
                trialModel = 0                
                
                outcome_risky_high = 10 if '_DCI_' in condition else 1000
                datetime_value = datetime.now()

                #att1_trial = 5
                #att2_trial = 12

                att1_trial = random.randrange(10,39)# trials starts at ZERO, we want to show the first attention check in the range [11-40] trials
                att2_trial = random.randrange(60,89)# trials starts at ZERO, we want to show the second attention check in the range [61-90] trials
                att1_option= random.choice(button_names)
                att2_option = random.choice(button_names)
                att1_choice = None
                att2_choice = None
                time_att = False
                points = 0

                add_new_user_details(datetime_value, mturk_id, user_id, ipaddress, condition, button_names, nonStationaryPos, outcome_risky_high, 
                                     trialModel, currentRound, currentTrial, att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, time_att, points)


                participants_pool[mturk_id] = IBL_Model(mturkID=mturk_id, userID=user_id, totalTrials=TRIALS, trial=trialModel, condition=condition,
                                                        nonStationaryPos=nonStationaryPos, outcome_risky_high=outcome_risky_high)

                # Set user_id cookie with session data
                response = make_response(redirect(url_for('task.task',mturk_id=mturk_id)))
                response.set_cookie('user_id', expires=expiration_time, httponly=True)

                return response
    else:
        return render_template('no_mturk.html')
    
    return render_template('index.html', mturk_id=mturk_id, form=form)

@task_bp.route('/task/', defaults={'mturk_id': None}, methods=['GET', 'POST'])
@task_bp.route('/task/<mturk_id>', methods=['GET', 'POST'])
def task(mturk_id=None):
    global totalRounds, totalTrials#, button_names, user_id, agent

    if mturk_id:
        # request.method == 'GET' or ('Referer' in request.headers and request.headers['Referer'] == request.url)
        if request.method == 'GET' and mturk_id is None:
            print("Getting in the GET")
            return reset_and_redirect()
        #mturk_id = request.args.get('mturk_id')  # Get the value of 'mturk_id' parameter from the URL

        user_id, ipaddress, condition, button_names, dynamicOutcome, trialModel, current_round, current_trial, att1T, att1O, att1C, att2T, att2O, att2C, timeOFAttentionCheck, points = get_user_details(mturk_id)
        if user_id is not None:
            """         print(f"Participant ID: {user_id}")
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

            print(f"points: {points}") """

            participant_data = []
            acc_value = []
            userOutcome = None
            notuserChoice = None
            notuserOutcome = None
            proportion = None
            bestproportion = None
            notbestproportion = None
                
        form = ButtonFormTask(mturk_id=mturk_id)
        
        form.button1.label.text = button_names[0]
        form.button2.label.text = button_names[1]
        
        if trialModel == 0:
            form.dynamic_text_Feedback.data = ""
            form.dynamic_text_Cue.data = ""

        if timeOFAttentionCheck == False:
            form.question.data = "Please pick one of the buttons below."
        
        if request.method == 'POST' and form.validate_on_submit():
            button_clicked = button_names[0] if form.button1.data else button_names[1]
            button_side = 'Left' if button_clicked == button_names[0] else 'Right'

            form.question.data = "Please pick one of the buttons below."

            if timeOFAttentionCheck == False:

                participant_data.append((mturk_id, user_id, ipaddress, condition, current_round, current_trial, button_clicked, button_side))
                probStat = round(random.random(), 3)
                probNonStat = round(random.random(), 3)

                outcomeStat = 0 if probStat <= 0.5 else 500
                outcomeNonStat = 0 if probNonStat <= 0.5 else dynamicOutcome

                userOutcome = outcomeStat if button_clicked == 'A' else outcomeNonStat
                notuserChoice = 'B' if button_clicked == 'A' else 'A'
                notuserOutcome = outcomeNonStat if button_clicked == 'A' else outcomeStat

                points +=userOutcome

                if "_FF" in condition:
                    form.dynamic_text_Feedback.data = f"<p>Your choice was: <b>{button_clicked}</b> and the outcome of your choice was: <b>{userOutcome}</b></p>.\
                <p>The choice you didn't pick was: <b>{notuserChoice}</b> and its outcome was: <b>{notuserOutcome}</b></p>"
                else:
                    form.dynamic_text_Feedback.data = f"<p>Your choice was: <b>{button_clicked}</b> and the outcome of your choice was: <b>{userOutcome}</b></p>"

                if "NUPIBL_" not in condition:## IBL model tracing the user
                    participants_pool[mturk_id].runFitModel(button_clicked, outcomeStat, outcomeNonStat, probStat, probNonStat)
                else:## generic IBL model
                    participants_pool[mturk_id].runGeneralModel(button_clicked, outcomeStat, outcomeNonStat, probStat, probNonStat)

                """if trialModel > 9 and ("_NIC_" not in condition):# model trials start in 0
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
                else:
                        form.dynamic_text_Cue.data = "" """

                #### Mesages to be shown in the next play ####

                if trialModel + 1 == att1T and att1C is None:
                    timeOFAttentionCheck=True
                    update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=timeOFAttentionCheck)
                    form.question.data = f"<span style='color: red;'>This is an attention check question, please select option <b>{att1O}</b>.</span>"
                    form.dynamic_text_Cue.data = ""
                elif trialModel + 1 == att2T and att2C is None:
                    timeOFAttentionCheck=True
                    update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=timeOFAttentionCheck)
                    form.question.data = f"<span style='color: red;'>This is an attention check question, please select option <b>{att2O}</b>.</span>"
                    form.dynamic_text_Cue.data = ""


                #### END Mesages to be shown in the next play ####

                current_trial += 1
                if current_trial > totalTrials:
                    current_trial = 1
                    current_round += 1
                    if current_round > totalRounds:
                        print("=== Rounds are over ===")

                        if mturk_id in participants_pool:
                            del participants_pool[mturk_id]
                        else:
                            print(f"mturk_id {mturk_id} not found in participants_pool")

                        update_round_trial_points(mturk_id, current_round, current_trial, points)
                        response = make_response(redirect(url_for('thank_you.thank_you', points=points)))
                        return response

                update_round_trial_points(mturk_id, current_round, current_trial, points)

            elif trialModel == att1T and timeOFAttentionCheck:
                timeOFAttentionCheck=False
                update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=timeOFAttentionCheck)
                update_attentionCheck(mturk_id, 1, button_clicked)
                form.dynamic_text_Feedback.data = ""
                
                """ if trialModel > 9 and ("_NIC_" not in condition):# model trials start in 0, in the no information cues condition it doesnt need to show extra information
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
                else:
                    form.dynamic_text_Cue.data = ""

                form.question.data = "Please pick one of the buttons below." """
            elif trialModel == att2T and timeOFAttentionCheck:
                timeOFAttentionCheck=False
                update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=timeOFAttentionCheck)
                update_attentionCheck(mturk_id, 2, button_clicked)
                form.dynamic_text_Feedback.data = ""

                if att1C != att1O and button_clicked != att2O:
                    participants_pool[mturk_id].save_all_data_to_files("excluded")
                    response = make_response(redirect(url_for('attention_failed.attention_check_failed')))
                    return response
            
                


            #if trialModel > 9 and ("_NIC_" not in condition) and ((trialModel + 1 != att1T and att1C is None) or (trialModel + 1 != att2T and att2C is None)):
            if trialModel > 9 and ("_NIC_" not in condition) and timeOFAttentionCheck == False and trialModel !=50:
                proportion, bestproportion, notbestproportion = getProportionLastOptions(mturk_id, trialModel-1, ('DCI' if '_DCI_' in condition else 'DCD'))  # analyse the last 10 elements
                dynamicThreshold = getUserModelThreshold(mturk_id, trialModel-1)

                if bestproportion is not None:
                    if 'NUPIBL_' in condition:## get the model accuracy for maximization of choices
                        acc_value = get_acc(mturk_id, trialModel - 1, tracing=False)
                    else:## get the model accuracy for syncronizing with the user choices
                        acc_value = get_acc(mturk_id, trialModel - 1, tracing=True)

                    if acc_value <= dynamicThreshold:
                        print(f"Accuracy for {mturk_id}, Trial {trialModel-1}: {acc_value}")
                        form.dynamic_text_Cue.data = f"<p>Option <b>{bestproportion}</b> was better than option <b>{notbestproportion}</b> {proportion} times in the last trials.</p>"
                    else:
                        print(f"Acc above threshold {acc_value}")
                        form.dynamic_text_Cue.data = ""
            else:
                form.dynamic_text_Cue.data = ""




        return render_template('task.html', mturk_id=mturk_id, form=form, currentRound=current_round, currentTrial=current_trial,
                                                    totalRounds=totalRounds, totalTrials=totalTrials, button_names=button_names,
                                                    user_id=user_id, participant_data=participant_data,
                                                    condition=condition, agent=participants_pool[mturk_id].agent, new_ModelACC=acc_value, points=points)
    else:
        return render_template('no_mturk.html')


@thank_you_bp.route('/thank_you')
def thank_you():
    points = request.args.get('points')
    # Clear the user_id cookie by setting its expiration time to a past value
    response = make_response(render_template('thank_you.html', points=points))
    #response.set_cookie('user_id', '', expires=0)
    return response

@attention_failed_bp.route('/attention_failed')
def attention_check_failed():
    response = make_response(render_template('attention_check_failed.html'))
    #response.set_cookie('user_id', '', expires=0)
    return response
  


################################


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
    response = make_response(redirect(url_for('home.home')))
    # Add other cookie names as needed
    cookies_to_clear = ['user_id', 'session']
    for cookie_name in cookies_to_clear:
        response.set_cookie(cookie_name, '', expires=0)
    return response



def getProportionLastOptions(mturk_id, trial_number, directionChange):

    start_trial = trial_number - 9
    end_trial = trial_number
    user_choices = []
    unique_trial = {}
    lastEV_S = None
    lastEV_R = None

    # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
    user_choices_values = db.session.query(IBLdata_Model.trial, IBLdata_Model.userChoice, IBLdata_Model.eV_Safe, IBLdata_Model.eV_Risky).filter(
        and_(IBLdata_Model.mturkID == mturk_id, IBLdata_Model.trial >= start_trial, IBLdata_Model.trial <= end_trial)).order_by(IBLdata_Model.trial).all()

    for trial, user_choice, ev_s, ev_r in user_choices_values:
        if trial not in unique_trial:
            unique_trial[trial] = user_choice
            user_choices.append(user_choice)
            lastEV_S = ev_s
            lastEV_R = ev_r
            #print(f"Mturk ID: {mturk_id}, Trial: {trial}, User Choices: {user_choices}")
    
    count = 0

    if lastEV_S == lastEV_R:
        """ if round(random.random(), 3) <= 0.5:
            count = 10 - user_choices.count('A')
            bestproportion = 'A'
            notbestproportion='B'
        else:
            count = 10 - user_choices.count('B')
            bestproportion = 'B'
            notbestproportion='A' """
    elif lastEV_S > lastEV_R:

        if directionChange == "DCD" and trial_number > 49 and trial_number < 59:
            for trial in range(50, 59):
                if trial in unique_trial and unique_trial[trial] != 'A':
                    count += 1
                elif trial not in unique_trial:
                    break
        else:
            count = 10 - user_choices.count('A')
        
        bestproportion = 'A'
        notbestproportion='B'
    else:## Risky option is better than Safe option
        if directionChange == "DCI" and trial_number > 49 and trial_number < 59:
            for trial in range(50, 59):
                if trial in unique_trial and unique_trial[trial] != 'B':
                    count += 1
                elif trial not in unique_trial:
                    break
        else:
            count = 10 - user_choices.count('B')
        
        bestproportion = 'B'
        notbestproportion='A'

    return f"{count}/10", bestproportion, notbestproportion


        




def saveDataToFile():
    
    mturk_id = task_bp.config['mturk_id']

    file_path = os.path.join(task_bp.config['file_location'], task_bp.config[mturk_id +'condition'])
    if not os.path.exists(file_path):
        os.makedirs(file_path)
        
    file_path = os.path.join(file_path, f"{task_bp.config[mturk_id +'condition']}.csv")

	# Split the header and data rows
    header = task_bp.config[mturk_id +'data'][0].split(';')
    rows = [row.split(';') for row in task_bp.config[mturk_id +'data'][1:]]

	# Create a DataFrame from the rows with the header
    df = pd.DataFrame(rows, columns=header)
    
    if not os.path.exists(file_path):
		# If the file doesn't exist, write DataFrame with header
        df.to_csv(file_path)
    else:
		# If the file exists, append DataFrame without writing header
        df.to_csv(file_path, mode='a', header=False)

def saveBehaviorToFile(accUser, behaviorUser):

    mturk_id = task_bp.config['mturk_id']

    acc_headers = [f"Acc_{i}" for i in range(10, task_bp.config['TRIALS']+1)]

    data_dict = {
		"MturkID": task_bp.config['mturk_id'],
		"ParticipantID": task_bp.config[mturk_id +'user_id'],
		"Condition": task_bp.config[mturk_id +'condition'],
		**{acc_header: acc for acc_header, acc in zip(acc_headers, accUser)},
		"UserMaxRate_beforeHalf": behaviorUser[0],
		"UserMaxRate_afterHalf": behaviorUser[1],
		"UserTypeBehavior": behaviorUser[2]
	}

    print(data_dict)

    df = pd.DataFrame(data_dict, index=[0])
    file_path = os.path.join(task_bp.config[mturk_id +'file_location'], task_bp.config[mturk_id +'condition'], f"_usersAccMaxRateBehavior.csv")
    if not os.path.exists(file_path):
		# If the file doesn't exist, write DataFrame with header
        df.to_csv(file_path, index=False)
    else:
		# If the file exists, append DataFrame without writing header
        df.to_csv(file_path, mode='a', header=False, index=False)





def add_new_user_details(datetime_value, mturk_id, participant_id, ip_address, condition, button_names, 
                         non_stationary_position, outcome_risky_high, trialModel, currentRound, currentTrial, 
                         att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, time_att, points):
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
            Time_att=time_att,
            Points=points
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

def update_round_trial_points(mturk_id, current_round, current_trial, current_points):
    try:
        user = UserDetails_Model.query.filter_by(mturkID=mturk_id).first()
        if user:
            user.currentRound = current_round
            user.currentTrial = current_trial
            user.points = current_points
            db.session.commit()
            #print(f"Updated current round, trial and points for {mturk_id}")
        else:
            print(f"User with MturkID {mturk_id} not found.")
    except Exception as e:
        db.session.rollback()
        print(f"Error updating current round, trial and points: {e}")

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
            points = user.points

            return participant_id, ipaddress, condition, button_names, dynamicOutcome, trialModel, current_round, current_trial, att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, timeOFAttentionCheck, points
        else:
            print(f"User with MturkID {mturk_id} not found.")
            return None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None
    except Exception as e:
        print(f"Error retrieving user details: {e}")
        return None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None


def get_acc(mturk_id, trial, tracing):
    try:
        acc = IBLdata_Model.query.filter_by(mturkID=mturk_id, trial=trial).first()
        if tracing:
            return acc.modelAcc_Sync
        else:
            return acc.modelAcc_Max
    except Exception as e:
        print(f"Error retrieving modelAcc: {e}")
        return None
    

def getUserModelThreshold(mturk_id, trial):
    try:
        thresold_value = DynamicThreshold_Model.query.filter_by(mturkID=mturk_id, trial=trial).first()
        print(f"thresold_value = {thresold_value.threshold}")
    except Exception as e:
        print(f"Error saving data: {e}")
    
    return thresold_value.threshold


            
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

""" if __name__ == '__main__':
    app.run(debug=True) """
