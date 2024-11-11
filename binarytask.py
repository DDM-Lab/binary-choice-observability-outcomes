from flask import Blueprint, render_template, request, redirect, url_for, make_response, session, jsonify, current_app
from forms import ButtonFormHome, ButtonFormTask, DropdownForm
#from database import  UserData_Model, IBLdata_Model,DynamicThreshold_Model
from datetime import datetime, timedelta
from ibl_model import IBL_Model
from fitting_decay import Fitting_IBL
import numpy as np
import csv
import os
import random
import uuid
import time
#import pandas as pd

from app import user_details_model, user_data_model, ibl_data_model,dynamic_threshold_data_model, user_behavior_data_model, fitting_data_model, trial_details_user

#import asyncio

from multiprocessing import Process, Queue

#testing_bp = Blueprint('testing', __name__)
home_bp = Blueprint('home', __name__)
task_bp = Blueprint('task', __name__)
personalize_bp = Blueprint('personalize', __name__)
process_decays_bp = Blueprint('process_decays', __name__)
attention_failed_bp = Blueprint('attention_failed', __name__)
thank_you_bp = Blueprint('thank_you', __name__)


NOISE = 0.25
DECAY = 0.5
DEFAULT_UTILITY = 30    
TRIALS = 100   
totalTrials = 100

button_names = ['A', 'B']

script_dir = os.path.dirname(os.path.abspath(__file__))

participants_pool ={}
fitting_pool = {}

result_queue = {}



@home_bp.route('/', defaults={'mturk_id': None}, methods=['GET', 'POST'])
@home_bp.route('/<mturk_id>', methods=['GET', 'POST'])
@home_bp.route('/home/<mturk_id>', methods=['GET', 'POST'])
def home(mturk_id=None):

    if mturk_id:

        try:
            #existing_user = user_details_model.search_data(mturk_id)
            existing_user = search_UserExist(mturk_id)
            if existing_user is None:
                random.shuffle(button_names)
                form = ButtonFormHome(mturk_id=mturk_id)
                # Calculate the expiration time (50 minutes from now)
                expiration_time = datetime.utcnow() + timedelta(minutes=50)

                if mturk_id not in session:
                    session[mturk_id] = mturk_id
                print(f"\nmturk_id: {session[mturk_id]}")
                
                if request.method == 'POST':

                    condition = request.form.get('condition')

                    user_id = generate_new_user_id()
                    ipaddress = request.remote_addr

                    nonStationaryPos = 'Left' if button_names[0] == 'B' else 'Right'
                    block = 1
                    trialModel = 1                
                    
                    outcome_risky_high = 10 if '_DCI' in condition else 1000

                    att1_trial = random.randrange(61,90)
                    att2_trial = random.randrange(61,90)
                    att1_option= random.choice(button_names)
                    att2_option = random.choice(button_names)
                    att1_choice = None
                    att2_choice = None
                    time_att = False
                    points = 0

                    add_new_user_details(mturk_id, user_id, ipaddress, condition, button_names, nonStationaryPos, outcome_risky_high, block,
                                        trialModel, att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, time_att, points)


                    participants_pool[mturk_id] = IBL_Model(mturkID=mturk_id, userID=user_id, totalTrials=TRIALS, block=block, trial=1, condition=condition,
                                                            nonStationaryPos=nonStationaryPos, outcome_risky_high=outcome_risky_high, decayValue=0.5)
                    
                    fitting_pool[mturk_id] = Fitting_IBL(mturkID=mturk_id, userID=user_id,totalTrials=TRIALS,condition=condition,
                                                        nonStationaryPos=nonStationaryPos)
                    
                    result_queue[mturk_id] = Queue()
                    # Set user_id cookie with session data
                    response = make_response(redirect(url_for('task.task',mturk_id=mturk_id)))
                    response.set_cookie('user_id', expires=expiration_time, httponly=True)

                    return response
                else:
                    """ available_conditions = ['IBLTP_DCIDCI_FP', 
                                            'IBLTP_DCIDCD_FP', 
                                            'IBLTP_DCDDCD_FP', 
                                            'IBLTP_DCDDCI_FP',
                                            'IBLTD_DCIDCI_FP', 
                                            'IBLTD_DCIDCD_FP', 
                                            'IBLTD_DCDDCD_FP', 
                                            'IBLTD_DCDDCI_FP']  # List of available conditions """
                    
                    """ available_conditions = ['IBLTP_DCIDCI_FP',  
                                            'IBLTP_DCDDCI_FP',
                                            'IBLTD_DCIDCI_FP', 
                                            'IBLTD_DCDDCI_FP']   """
                    
                    #available_conditions = ['IBLTP_DCIDCI_FP']  # List of available conditions ## PERSONALIZED
                    #available_conditions = ['IBLTD_DCIDCI_FP']  # List of available conditions ## DEFAULT
                    
                    available_conditions = ['All_DCIDCI_FP']  # List of available conditions ## RECOMMENDATION ALL THE TIME
                    #available_conditions = ['All_DCIDCD_FP']
                    #available_conditions = ['All_DCDDCD_FP']
                    #available_conditions = ['All_DCDDCI_FP']

                    condition = choose_balanced_condition(available_conditions)

                    #session[f"{mturk_id}_condition"] = condition
                    #condition = session.get(f"{mturk_id}_condition", None)


                    if condition is None:
                        print(f"No suitable condition found. ->{mturk_id}")
                    else:
                        print(f"Chosen condition: {condition} ->{mturk_id}")
            
            else:
                return render_template('user_exists.html')
        except Exception as e:
            # Handle any exceptions that might occur during the search_data call
            print("An error occurred in if mturk_id: ", e)

    else:
        return render_template('no_mturk.html')
    
    return render_template('indexExp2.html', mturk_id=mturk_id, form=form, condition=condition)

@task_bp.route('/task/', defaults={'mturk_id': None}, methods=['GET', 'POST'])
@task_bp.route('/task/<mturk_id>', methods=['GET', 'POST'])
def task(mturk_id=None):
    global totalTrials#, button_names, user_id, agent, totalRounds

    

    if mturk_id:
        
        #general_ACC = "-"
        #personalized_ACC = "-"
        #message0 = "-"
        message1 = "-"
        message2  = "-"
        message3  = "-"
        #message5 = "-"
        #blendedV_A= "-"
        #blendedV_B= "-"
        #model_C = "-"
        bla = []
        blb = []

        if request.method == 'GET' and mturk_id is None:
            print("Getting in the GET ->{mturk_id}")
            return reset_and_redirect()
        
        if request.method == 'POST' and request.form.get('test') == '1':

            button_label = request.form.get('buttonLabel')
            test_data = request.form.get('test')

            # Now you can use the 'button_label' and 'test_data' variables as needed
            #print('Button Label:', button_label)
            #print('Test Data:', test_data)

            #print(form)
            return 'Processing complete!'
        

        #user_id, ipaddress, condition, button_names, dynamicOutcome, trialModel, att1T, att1O, att1C, att2T, att2O, att2C, timeOFAttentionCheck, points = get_user_details(mturk_id)
        user_id, condition, button_names, dynamicOutcome, block, trialModel, att1T, att1O, att1C, att2T, att2O, att2C, timeOFAttentionCheck, points = get_user_details(mturk_id)


        if user_id is not None:

            acc_value = []
            userOutcome = None
            notuserChoice = None
            notuserOutcome = None
            current_trial = trialModel

                
        form = ButtonFormTask(mturk_id=mturk_id)
        
        form.button1.label.text = button_names[0]
        form.button2.label.text = button_names[1]
              
        if trialModel == 1:
            button_clicked = None
            form.dynamic_text_Cue.data = "<div class='text-box-empty'><p>TEST</p><p>TEST</p><p>TEST</p><p>TEST</p><p>TEST</p></div>"
  
            if '_FF' in condition:
                form.dynamic_text_Feedback.data = "<div class='text-box-empty'><p>TEST</p><p>TEST</p><p>TEST</p></div>"
            else:
                form.dynamic_text_Feedback.data = "<div class='text-box-empty'><p>TEST</p><p>TEST</p></div>"

        if timeOFAttentionCheck == False:
            form.question.data = "Please pick one of the buttons below."

        trial_details_user.update_data(mturkID=mturk_id, new_data={'Question':form.question.data})
 
        if request.method == 'POST' and request.json.get('test') == 2:
        #if request.method == 'POST' and form.validate_on_submit():
            
            button_labelClicked = request.json.get('buttonLabel')
            
            button_clicked = button_names[0] if button_names[0] == button_labelClicked else button_names[1]            
            button_side = 'Left' if button_clicked == button_names[0] else 'Right'

            form.question.data = "Please pick one of the buttons below."
            trial_details_user.update_data(mturkID=mturk_id, new_data={'Question':form.question.data})

            if timeOFAttentionCheck == False:

                probStat = round(random.random(), 3)
                probNonStat = round(random.random(), 3)

                outcomeStat = 0 if probStat <= 0.5 else 500
                outcomeNonStat = 0 if probNonStat <= 0.5 else dynamicOutcome

                userOutcome = outcomeStat if button_clicked == 'A' else outcomeNonStat
                notuserChoice = 'B' if button_clicked == 'A' else 'A'
                notuserOutcome = outcomeNonStat if button_clicked == 'A' else outcomeStat

                points +=userOutcome
                #### we need to update the points before calling the Model, 
                # so that on the last decision we have the current points value already store in the database 
                # since is on the last call of the model that all the data is recorded into files
                update_points(mturk_id, points)

                
                
                if "_FF" in condition:
                    form.dynamic_text_Feedback.data = f"<div class='text-box'><p style='text-align: left; text-indent: 80px;'><b>Feedback:</b></p><p style='text-indent: 140px; text-align: justify;'>Your choice was: <b>{button_clicked}</b> and the outcome of your choice was: <b>{userOutcome}</b></p>\
                <p style='text-indent: 140px; text-align: justify;'>The choice you didn't pick was: <b>{notuserChoice}</b> and its outcome was: <b>{notuserOutcome}</b></p></div>"
                else:
                    form.dynamic_text_Feedback.data = f"<div class='text-box'><p style='text-align: left; text-indent: 80px;'><b>Feedback:</b></p><p style='text-indent: 140px; text-align: justify;'>Your choice was: <b>{button_clicked}</b> and the outcome of your choice was: <b>{userOutcome}</b></p><p> </p></div>"

                trial_details_user.update_data(mturkID=mturk_id, new_data={'Feedback':form.dynamic_text_Feedback.data})
                
                if block == 1 or (block == 2 and "All_" in condition ):# we are in block 1 where no model is run regardless of the condition or in block 2 with no model and the recommendation is present all the time after trial 10
                   participants_pool[mturk_id].runNO_Model(button_clicked, outcomeStat, outcomeNonStat, probStat, probNonStat)
                else:
                    ## we are in block 2 and the IBL model either is tracing the user in a personalized way or with default decay
                    bla, blb = participants_pool[mturk_id].runModel(button_clicked, outcomeStat, outcomeNonStat, probStat, probNonStat)
                
                #### Mesages to be shown in the next play ####

                if trialModel + 1 == att1T and att1C is None and block == 1:
                    timeOFAttentionCheck=True
                    update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=True)
                    form.question.data = f"<span style='color: red;'>This is an attention check question, please select option <b>{att1O}</b>.</span>"
                    if '_FF' in condition:
                        form.dynamic_text_Feedback.data = "<div class='text-box-empty'><p>TEST</p><p>TEST</p><p>TEST</p></div>"
                    else:
                        form.dynamic_text_Feedback.data = "<div class='text-box-empty'><p>TEST</p><p>TEST</p></div>"
                    trial_details_user.update_data(mturkID=mturk_id, new_data={'Question':form.question.data})
                elif trialModel + 1 == att2T and att2C is None and block == 2:
                    timeOFAttentionCheck=True
                    update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=True)
                    form.question.data = f"<span style='color: red;'>This is an attention check question, please select option <b>{att2O}</b>.</span>"
                    if '_FF' in condition:
                        form.dynamic_text_Feedback.data = "<div class='text-box-empty'><p>TEST</p><p>TEST</p><p>TEST</p></div>"
                    else:
                        form.dynamic_text_Feedback.data = "<div class='text-box-empty'><p>TEST</p><p>TEST</p></div>"
                    trial_details_user.update_data(mturkID=mturk_id, new_data={'Question':form.question.data})

                #### END Mesages to be shown in the next play ####



                current_trial += 1
                trial_details_user.update_data(mturkID=mturk_id, new_data={'CurrentTrial':current_trial})

                if current_trial > totalTrials:
                    if block == 2:
                        
                        print(f"=== Trials are over === ->{mturk_id}")
                        
                        if mturk_id in participants_pool:
                            participants_pool.pop(mturk_id)
                        else:
                            print(f"mturk_id= {mturk_id} not found in participants_pool")

                        return jsonify({'redirect': True, 'redirect_url': url_for('thank_you.thank_you', mturk_id=mturk_id)})
                        """ response = make_response(redirect(url_for('thank_you.thank_you', mturk_id=mturk_id)))
                        return response """
                    else:
                        print(f"=== Preparing Block 2 === ->{mturk_id}")

                        return jsonify({'redirect': True, 'redirect_url': url_for('personalize.personalize', mturk_id=mturk_id)})
                        """ response = make_response(redirect(url_for('personalize.personalize', mturk_id=mturk_id)))
                        return response """


            elif trialModel == att1T and timeOFAttentionCheck:
                timeOFAttentionCheck=False
                update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=False)
                update_attentionCheck(mturk_id, 1, button_clicked)
                if '_FF' in condition:
                    form.dynamic_text_Feedback.data = f"<div class='text-box-empty'><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p></div>"
                else:
                    form.dynamic_text_Feedback.data = f"<div class='text-box-empty'><p>&nbsp;</p><p>&nbsp;</p></div>"
                trial_details_user.update_data(mturkID=mturk_id, new_data={'Feedback':form.dynamic_text_Feedback.data})
            elif trialModel == att2T and timeOFAttentionCheck:
                timeOFAttentionCheck=False
                update_TimeAttentionCheck(mturk_id=mturk_id, timeOFAttentionCheck=False)
                update_attentionCheck(mturk_id, 2, button_clicked)
                if '_FF' in condition:
                    form.dynamic_text_Feedback.data = f"<div class='text-box-empty'><p>&nbsp;</p><p>&nbsp;</p><p>&nbsp;</p></div>"
                else:
                    form.dynamic_text_Feedback.data = f"<div class='text-box-empty'><p>&nbsp;</p><p>&nbsp;</p></div>"
                trial_details_user.update_data(mturkID=mturk_id, new_data={'Feedback':form.dynamic_text_Feedback.data})

                if att1C != att1O and button_clicked != att2O:
                    participants_pool[mturk_id].save_all_data_to_files("excluded")

                    if mturk_id in participants_pool:
                        del participants_pool[mturk_id]
                    else:
                        print(f"mturk_id= {mturk_id} not found in participants_pool excluded")

                    
                    return jsonify({'redirect': True, 'redirect_url': url_for('attention_failed.attention_check_failed', mturk_id=mturk_id)})
                    """ response = make_response(redirect(url_for('attention_failed.attention_check_failed', mturk_id=mturk_id)))
                    return response """
            
                
                ## When showing the attention check the current trial hasnt got yet information, so the last 10 elements dont include it
            if (trialModel == att1T and att1C is None) or (trialModel == att2T and att2C is None):
                eevA, eevB, lengthEEVA, lengthEEVB = getExperienceEVLastOptions(mturk_id, trialModel-1, block)  # analyse the last 10 elements
                dynamicThreshold = getUserModelThreshold(mturk_id, trialModel-1, block)
                #personalized_ACC, general_ACC = get_acc(mturk_id, trialModel-1, block)
                message1, message2 = getACC_values(mturk_id, trialModel-1, block)
                #message3 = getEEV_Values(mturk_id, trialModel-1)
                #lengthEEVA, lengthEEVB = getEEV_Values(mturk_id, trialModel-1, block)
                #blendedV_A, blendedV_B, model_C = getModelDetails(mturk_id, trialModel-1)
            else:
                eevA, eevB, lengthEEVA, lengthEEVB = getExperienceEVLastOptions(mturk_id, trialModel, block)  # analyse the last 10 elements
                dynamicThreshold = getUserModelThreshold(mturk_id, trialModel, block)
                #personalized_ACC, general_ACC = get_acc(mturk_id, trialModel, block)
                message1, message2 = getACC_values(mturk_id, trialModel, block)
                #message3 = getEEV_Values(mturk_id, trialModel)
                #lengthEEVA, lengthEEVB = getEEV_Values(mturk_id, trialModel, block)
                #blendedV_A, blendedV_B, model_C = getModelDetails(mturk_id, trialModel)
            

            print(f"EEVA = {eevA}, and EEVB = {eevB} ->{mturk_id}")

            if trialModel >= 10 and timeOFAttentionCheck == False:

                if eevA is not None or eevB is not None:
                    """ if 'NUPIBL_' in condition:## get the model accuracy for maximization of choices
                        acc_value = general_ACC
                    else:## get the model accuracy for syncronizing with the user choices
                        acc_value = personalized_ACC """

                    if dynamicThreshold:
                        """ if (trialModel == att1T and att1C is None) or (trialModel == att2T and att2C is None):
                            print(f"Accuracy for {mturk_id}, Trial {trialModel-1}: {acc_value}")
                        else:
                            print(f"Accuracy for {mturk_id}, Trial {trialModel}: {acc_value}") """

                        if eevA is None:
                            textEEVA = "You have <b>not</b> selected option <b>A</b> in the past 10 trials.<p>&nbsp;</p>"
                        else:
                            textEEVA = f"You have selected option <b>A</b> <b>{len(lengthEEVA)}</b> times in the past 10 trials, and it has given you an average of <b>{eevA}</b> points."
                            
                        if eevB is None:
                            textEEVB = "While you have <b>not</b> selected option <b>B</b> in the past 10 trials.<p>&nbsp;</p>"
                        else:
                            textEEVB = f"While you have selected option <b>B</b> <b>{len(lengthEEVB)}</b> times in the past 10 trials, and it has given you an average of <b>{eevB}</b> points."

                        
                        """ form.dynamic_text_Cue.data = f"<div class='text-box'><p style='text-align: left; text-indent: 80px;'>\
                        <b>Relative Benefits:</b></p><p style='text-indent: 140px; text-align: justify;'>\
                        {textEEVA}</p>\
                        <p style='text-indent: 140px; text-align: justify;'>{textEEVB}</p></div>" """

                        form.dynamic_text_Cue.data = f"<p style='text-align: justify;'>\
                        {textEEVA}</p>\
                        <p style='text-align: justify;'>{textEEVB}</p></div>"
                        trial_details_user.update_data(mturkID=mturk_id, new_data={'Cue':form.dynamic_text_Cue.data})

                    else:
                        #print(f"Acc above threshold {acc_value}")
                        form.dynamic_text_Cue.data = "<div class='text-box-empty'><p>TEST</p><p>TEST</p><p>TEST</p><p>TEST</p><p>TEST</p></div>"
                        trial_details_user.update_data(mturkID=mturk_id, new_data={'Cue':form.dynamic_text_Cue.data})
            else:
                form.dynamic_text_Cue.data = "<div class='text-box-empty'><p>TEST</p><p>TEST</p><p>TEST</p><p>TEST</p><p>TEST</p></div>"
                trial_details_user.update_data(mturkID=mturk_id, new_data={'Cue':form.dynamic_text_Cue.data})
            
            # Send JSON response with updated data
            try:
                user_trial = trial_details_user.search_data(mturkID=mturk_id)
                if user_trial is not None:

                    response_data = {
                        'mturk_id': mturk_id,
                        'current_block': user_trial.get("CurrentBlock"),
                        'current_trial': user_trial.get("CurrentTrial"),
                        'totalTrials': totalTrials,
                        'points': user_trial.get("Points"),
                        'question': user_trial.get("Question"),
                        'feedback': user_trial.get("Feedback"),
                        'cue': user_trial.get("Cue"),
                        'dynamic_text_Cue_Exists': "Absent" if "TEST" in user_trial.get("Cue") else "Present",
                        'message3': message1,
                        'message4': message2,
                        'eva':lengthEEVA,
                        'evb':lengthEEVB,
                        'bla':bla,
                        'blb':blb,
                        'redirect': False
                    }

                    return jsonify(response_data) 
                else:
                    print(f"Task cant find user_trial data for mturkid -> {mturk_id}")
            except Exception as e:
                # Handle any exceptions that occur
                print(f"Task cant find user_trial data for mturkid -> {mturk_id}", str(e))

        return render_template('task.html', mturk_id=mturk_id, form=form, currentTrial=current_trial, currentBlock=block,
                                    totalTrials=totalTrials, condition=condition, points=points, dynamic_text_Cue_Exists= "Absent")
        """ return render_template('task.html', mturk_id=mturk_id, form=form, currentTrial=current_trial,
                                    totalTrials=totalTrials, condition=condition,
                                    general_ModelACC=general_ACC, personalized_ModelACC=personalized_ACC, 
                                    points=points, blA=blendedV_A, blB=blendedV_B, modelC=model_C, message3=message1, message4=message2, message5 = message3)
 """        
    else:
        return render_template('no_mturk.html')


@personalize_bp.route('/personalize/<mturk_id>', methods=['GET'])
def personalize(mturk_id=None):
    #print("personalize")

    condition, points = get_user_ConditionPoints(mturk_id)

    print(f"In personalize received the condition {condition} ->{mturk_id}")

    if "IBLTD_" in condition or "All_" in condition:
        proceed = True
    else:
        proceed = False

    ## initialize the second Block
    update_Block_Trial(mturk_id, condition)

    response = make_response(render_template('personalize.html', mturk_id=mturk_id, proceed=proceed))
    return response

@process_decays_bp.route('/process_decays/<mturk_id>', methods=['GET','POST'])
def process_decays(mturk_id=None):
    #print("process_decays")

    #mturk_id = request.args.get('mturk_id')
    proceed = request.args.get('proceed')

    ## get an array with the trial and user decision from Block 1
    userDecisions = getUserDecisionsBlock1(mturk_id)

    if proceed == 'true':

        bestDecay = 0.5
        print(f"Default Decay ={bestDecay} ->{mturk_id}")

    else:
        ## run the fitting
        ## get the lowest RMSE pair with higher decay
        #bestDecay = fitting_pool[mturk_id].runFiting(userDecisions)

        try:
            tracingPresent = True
            result_queue[mturk_id] = Queue()
            bestDecayProcess = Process(target=runFiting, args=(mturk_id, userDecisions, result_queue[mturk_id], fitting_pool, tracingPresent))
            bestDecayProcess.start()
            # Wait for the process to finish
            bestDecayProcess.join()

            # Retrieve the result from the queue
            bestDecay = result_queue[mturk_id].get()


        except Exception as e:
            print(f"Error processing Best Decay setting decay to DEFAULT ->{mturk_id}")
            bestDecay = 0.5000
        finally:
            print(f"Best Decay ={bestDecay} ->{mturk_id}")
            


        """ loop = asyncio.get_event_loop()
        bestDecay = await loop.run_in_executor(None, fitting_pool[mturk_id].runFiting, userDecisions)
        print(f"Best Decay = {bestDecay} -> {mturk_id}")
 """

    
    user_id, condition, nonStationaryPos = getuserID_Condition_NonStaPos(mturk_id)
    outcome_risky_high = 10 if 'DCI_' in condition else 1000

    # initialize the IBL model for the participant with the new decay
    participants_pool[mturk_id] = IBL_Model(mturkID=mturk_id, userID=user_id, totalTrials=TRIALS, block=2, trial=1, condition=condition,
                                                        nonStationaryPos=nonStationaryPos, outcome_risky_high=outcome_risky_high, decayValue=bestDecay)
    
    if "All_" not in condition:
        # prepopulate the IBL model
        participants_pool[mturk_id].prepopulateAgent(userDecisions)
    

    return "Processing complete!"




def runFiting(mturk_id, userDecisions, result_queue, fitting_pool, tracing):
    try:
        res = fitting_pool[mturk_id].runFiting(userDecisions, tracing)
        result_queue.put(res)  # Put the result into the queue
    except Exception as e:
        print(f"Error retrieving runFiting: {e}  -> {mturk_id}")

#@thank_you_bp.route('/thank_you/<mturk_id>', methods=['GET'])
@thank_you_bp.route('/thank_you/<mturk_id>')
def thank_you(mturk_id=None):
    #points = request.args.get('points')

    conditionUser, pointsUser = get_user_ConditionPoints(mturk_id)

    deleteUserData(mturk_id)

    # Clear the user_id cookie by setting its expiration time to a past value
    response = make_response(render_template('thank_you.html', points=pointsUser, mturk_id=mturk_id, condition=conditionUser))

    session.pop(mturk_id, None)
    #session.pop(f"{mturk_id}_condition", None)

    return response

@attention_failed_bp.route('/attention_failed/<mturk_id>')
def attention_check_failed(mturk_id=None):

    external_url = f"https://cmu.ca1.qualtrics.com/jfe/form/SV_6xLCTn7xswBxTb8?uid={mturk_id}"

    session.pop(mturk_id, None)
    #session.pop(f"{mturk_id}_condition", None)
    
    return redirect(external_url)











################################










def deleteUserData(mturk_id):
    ## Delete all the data for the mturkID participant
    try:
        user_details_model.delete_participant_data(mturk_id)
        user_data_model.delete_participant_data(mturk_id)
        ibl_data_model.delete_participant_data(mturk_id)
        user_behavior_data_model.delete_participant_data(mturk_id)
        dynamic_threshold_data_model.delete_participant_data(mturk_id)
        fitting_data_model.delete_participant_data(mturk_id)
        trial_details_user.delete_participant_data(mturk_id)

        result_queue.pop(mturk_id)
        fitting_pool.pop(mturk_id)
    except Exception as e:
            print(f"Error while deleteUserData: {e} ->{mturk_id}")

def getUserDecisionsBlock1(mturk_id):

    dataBlock1 = []
    
    try:
        
        user_data = user_data_model.search_data_block(mturkID=mturk_id, block_trial=None)

        for trial_block, data in user_data.items():
            trial = data.get('Trial', None)
            userDecision = data.get('UserChoice', None)
            statOutcome = data.get('StatOutcome', None)
            nonStatOutcome = data.get('NonStatOutcome', None)
            block = data.get('Block', None)

            if block == 1:
                dataBlock1.append([trial, userDecision,statOutcome, nonStatOutcome])
        
        
    except Exception as e:
        print(f"Error retrieving user details: {e} ->{mturk_id}")
        return None
    
    return dataBlock1




def getEEV_Values(mturk_id, trial, block_num):
    eev_a = []
    eev_b = []

    if trial > 10: ## trial number starts in 1
        # calculate ACC for the last 10 elements 
        start_trial = trial - 9
    else:
        #calculates ACC for the first existing elements 
        start_trial = 1

    end_trial = trial 

    try:

        user_values = user_data_model.search_data_StartEnd(mturkID=mturk_id, block_trial_start=f'{block_num}_{start_trial}', block_trial_end=f'{block_num}_{end_trial}')

        for trial_block, data in user_values.items():
            trial = data.get('Trial', None)
            user_c = data.get('UserChoice', None)
            outcStat = data.get('StatOutcome', None)
            outcNonStat = data.get('NonStatOutcome', None)

            #if trial not in unique_trial_user:
                #unique_trial_user[trial] = user_Max
            if user_c == 'A':
                eev_a.append(outcStat)
            else:
                eev_b.append(outcNonStat)
    except Exception as e:
        print(f"Error retrieving user details: {e} ->{mturk_id}")
        #return None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None
        return None, None

    return eev_a, eev_b


def generate_user_id():
    user_id = str(uuid.uuid4())
    user_id = user_id.replace('-', '')  # Remove dashes from UUID
    # Return the first 6 characters of the UUID as string
    return str(user_id[:6])

def generate_new_user_id():
    while True:
        user_id = generate_user_id()
        try:
            #existing_userID = UserDetails_Model.query.filter_by(participantID=user_id).one()
            existing_userID = user_details_model.search_by_participantID(participantID=user_id)
            if existing_userID is None:
                break
        except Exception:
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


def getExperienceEVLastOptions(mturk_id, trial_number, block_num):

    eev_a = []
    eev_b = []
    ev_a = None
    ev_b = None


    if trial_number > 10: ## trial number starts in 1
        # calculate ACC for the last 10 elements 
        start_trial = trial_number - 9
    else:
        #calculates ACC for the first existing elements 
        start_trial = 1

    end_trial = trial_number

    try:
        user_values = user_data_model.search_data_StartEnd(mturkID=mturk_id, block_trial_start=f'{block_num}_{start_trial}', block_trial_end=f'{block_num}_{end_trial}')

        for block_trial, data  in user_values.items():
            trial= data.get('Trial', None)
            user_c= data.get('UserChoice', None)
            outcStat= data.get('StatOutcome', None)
            outcNonStat= data.get('NonStatOutcome', None)
            eva= data.get('EEV_A', None)
            evb= data.get('EEV_B', None)

            if trial == trial_number:
                ev_a= eva
                ev_b = evb
            if user_c == 'A':
                eev_a.append(outcStat)
            else:
                eev_b.append(outcNonStat)
    except Exception as e:
        print(f"Error retrieving user details: {e} ->{mturk_id}")
        return None, None, None, None

    return ev_a, ev_b, eev_a, eev_b  



def add_new_user_details(mturk_id, participant_id, ip_address, condition, button_names, 
                         non_stationary_position, outcome_risky_high, block, trialModel, 
                         att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, time_att, points):
    try:
        # Create a new UserDetails_Model instance
       
        new_user = {
            'ParticipantID':participant_id,
            'IpAddress':ip_address,
            'Condition':condition,
            'Button_names':','.join(button_names),
            'NonStationaryPosition':non_stationary_position,
            'Outcome_risky_high':outcome_risky_high,
            'Block' : block,
            'TrialModel':trialModel,
            'Att1_trial': att1_trial,
            'Att1_option': att1_option,
            'Att1_choice': att1_choice,
            'Att2_trial': att2_trial,
            'Att2_option': att2_option,
            'Att2_choice': att2_choice, 
            'Time_att':time_att,
            'Points':points
        }


        user_details_model.insert_data(mturkID=mturk_id, data=new_user)

        new_user_trial = {
            'ParticipantID':participant_id,
            'CurrentBlock':block,
            'CurrentTrial':trialModel,
            'Points': points,
            'Question':'',
            'Feedback':'',
            "Cue":''
        }
        
        trial_details_user.insert_data(mturkID=mturk_id, data=new_user_trial)


        #print(f"New user details added successfully! ->{mturk_id}")
    except Exception as e:
        print(f"Error adding new user details: {str(e)} ->{mturk_id}")
    

def choose_balanced_condition(available_conditions):
    # Get the counts of distinct conditions
    # Create a dictionary to store the counts of conditions in the database

    condition_counts = user_details_model.get_distinct_conditions_counts()
    #condition_counts = {condition: count for condition, count in distinct_conditions_counts}

    if not condition_counts:
        # If there are no conditions in the database, choose randomly from available_conditions
        return random.choice(available_conditions) if available_conditions else None

    # Check if all possible conditions exist in the database
    all_conditions_exist = set(available_conditions).issubset(condition_counts.keys())

    if not all_conditions_exist:
        # Choose randomly from the conditions that don't exist in the database
        conditions_not_in_database = list(set(available_conditions) - condition_counts.keys())
        return random.choice(conditions_not_in_database)

    # Calculate the minimum count among conditions in the database
    min_count = min(condition_counts.values())

    # Find conditions with the minimum count
    balanced_conditions = [condition for condition, count in condition_counts.items() if count == min_count]

    # Choose randomly from the balanced conditions
    chosen_condition = random.choice(balanced_conditions)

    return chosen_condition

def update_Block_Trial(mturk_id, condition):
    try:
        #user = UserDetails_Model.search_data(mturkID=mturk_id)
        #if user:
        update_data = {'Outcome_risky_high':10 if 'DCI_' in condition else 1000,
        'Block' : 2,
        'TrialModel':1}

        user_details_model.update_data(mturkID=mturk_id, new_data=update_data)

        trial_data = {'CurrentBlock':2, 
                      'CurrentTrial':1}
        trial_details_user.update_data(mturkID=mturk_id, new_data=trial_data)

            #print(f"Updated current round, trial and points for {mturk_id}")
        #else:
        #    print(f"User with MturkID {mturk_id} not found.")
    except Exception as e:
        print(f"Error updating current block and trial: {e} ->{mturk_id}")

#def update_round_trial_points(mturk_id, current_round, current_trial, current_points):
def update_points(mturk_id, current_points):
    try:
        #user = UserDetails_Model.search_data(mturkID=mturk_id)
        #if user:
        update_data = {'Points':current_points}

        user_details_model.update_data(mturkID=mturk_id, new_data=update_data)
        #print(f"Updated current round, trial and points for {mturk_id}")
        #else:
        #    print(f"User with MturkID {mturk_id} not found.")
    except Exception as e:
        print(f"Error updating current round, trial and points: {e} ->{mturk_id}")



def get_user_details(mturk_id):
    try:
        user = user_details_model.search_data(mturkID=mturk_id)
        if user:
            participant_id = user.get('ParticipantID')
            #ipaddress = user.ipAddress
            condition = user.get('Condition')
            button_names = user.get('Button_names').split(',') if user.get('Button_names') else []
            dynamicOutcome = user.get('Outcome_risky_high')
            block = user.get('Block')
            trialModel = user.get('TrialModel')
            att1_trial = user.get('Att1_trial')
            att1_option = user.get('Att1_option')
            att1_choice= user.get('Att1_choice')
            att2_trial = user.get('Att2_trial')
            att2_option = user.get('Att2_option')
            att2_choice= user.get('Att2_choice')
            timeOFAttentionCheck = user.get('Time_att')
            points = user.get('Points')

            trial_data = {
                'CurrentBlock':block,
                'CurrentTrial':trialModel,
                'Points': points,
                'Question':'',
                'Feedback':'',
                "Cue":''
            }
            trial_details_user.update_data(mturkID=mturk_id, new_data=trial_data)

            #return participant_id, ipaddress, condition, button_names, dynamicOutcome, trialModel, current_round, current_trial, att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, timeOFAttentionCheck, points
            return participant_id, condition, button_names, dynamicOutcome, block, trialModel, att1_trial, att1_option, att1_choice, att2_trial, att2_option, att2_choice, timeOFAttentionCheck, points
        else:
            print(f"User with MturkID {mturk_id} not found, get_user_details.")
            #return None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None
            return None, None, None, None, None, None, None, None, None, None, None, None, None, None
    except Exception as e:
        print(f"Error retrieving user details: {e} ->{mturk_id}")
        #return None, None, None, None, None, None, None, None, None, None, None, None, None, None, None, None
        return None, None, None, None, None, None, None, None, None, None, None, None, None, None
    
def get_user_ConditionPoints(mturk_id):
    try:
        user = user_details_model.search_data(mturkID=mturk_id)
        if user:
            condition = user.get('Condition')
            points = user.get('Points')

            return condition, points
        else:
            print(f"User with MturkID {mturk_id} not found, get_user_ConditionPoints.")
            return None, None
    except Exception as e:
        print(f"Error retrieving user details: {e} ->{mturk_id}")
        return None, None
   

def get_acc(mturk_id, trial, block_num):
    try:
        acc = ibl_data_model.search_data_StartEnd(mturkID=mturk_id, block_trial=f'{block_num}_{trial}')
        
        return acc.get('ModelAcc_Sync'), acc.get('ModelAcc_Max')
        
    except Exception as e:
        print(f"Error retrieving modelAcc: {e} ->{mturk_id}")
        return None, None
    

def getACC_values(mturk_id, trial, block_num):
    if trial > 10: ## trial number starts in 1
            # calculate ACC for the last 10 elements 
            start_trial = trial - 9
    else:
        #calculates ACC for the first existing elements 
        start_trial = 1

    end_trial = trial 
    modelWasSyncUser = []
    modelChooseMax = []
    unique_trial_model = {}


    try:

        model_values = ibl_data_model.search_data_StartEnd(mturkID=mturk_id, block_trial_start=f'{block_num}_{start_trial}', block_trial_end=f'{block_num}_{end_trial}')

        if model_values is not None:
        #for trial, model_Sync, model_Max in model_values:
            for trial_block, data in model_values.items():
                trial = data.get('Trial', None)
                model_Sync = data.get('ModelAcc_Sync', None)
                model_Max = data.get('ModelAcc_Max', None)

                if trial not in unique_trial_model and model_Sync != None and model_Max != None:
                    unique_trial_model[trial] = model_Sync
                    #if "NUPIBL_" not in self.condition:
                    modelWasSyncUser.append(model_Sync)
                    modelChooseMax.append(model_Max)
        
    except Exception as e:
        print(f"Error retrieving modelAcc: {e} ->{mturk_id}")
        return None, None

    return modelWasSyncUser, modelChooseMax
    
def getUserModelThreshold(mturk_id, trial, block_num):
    hasData = False
    try:
        #thresold_value = DynamicThreshold_Model.query.filter_by(mturkID=mturk_id, trial=trial, block=block_num).first()
        thresold_value = dynamic_threshold_data_model.search_data(mturkID=mturk_id, block_trial=f'{block_num}_{trial}')
       
        if thresold_value is not None:
            hasData = True
    except Exception as e:
        print(f"Error getUserModelThreshold data: {e} ->{mturk_id}")
    
    return hasData



def getuserID_Condition_NonStaPos(mturk_id):
    try:
        userdetails = user_details_model.search_data(mturkID=mturk_id)
        if userdetails:
            # Accessing specific keys from the userdetails dictionary
            participantID = userdetails.get('ParticipantID', None)
            condition = userdetails.get('Condition', None)
            nonStationaryPosition = userdetails.get('NonStationaryPosition', None)
            # Access other keys as needed
        #print(f"got user details = {userdetails.participantID} ->{mturk_id}")
    except Exception as e:
        print(f"Error getuserID_Condition_NonStaPos data: {e} ->{mturk_id}")
        return None,None,None
    
    return participantID, condition, nonStationaryPosition


            
def update_attentionCheck(mturk_id, questiontoUpdate, userchoice):
    try:
        user = user_details_model.search_data(mturkID=mturk_id)
        if user:
            if questiontoUpdate == 1:
                update_data = {'Att1_choice':userchoice}
            else:
                update_data = {'Att2_choice':userchoice}
            #print(f"Updated user choice for attention check question ->{mturk_id}")
             
            user_details_model.update_data(mturkID=mturk_id, new_data=update_data)
        else:
            print(f"User with MturkID {mturk_id} not found, update_attentionCheck.")
    except Exception as e:
        print(f"Error user choice for attention check question: {e} ->{mturk_id}")
   
def  update_TimeAttentionCheck(mturk_id, timeOFAttentionCheck):
    try:
        user = user_details_model.search_data(mturkID=mturk_id)
        if user:
            update_data = {'Time_att':timeOFAttentionCheck}
            user_details_model.update_data(mturkID=mturk_id, new_data=update_data)
            #print(f"Updated time of attention check question ->{mturk_id}")
        else:
            print(f"User with MturkID {mturk_id} not found, update_TimeAttentionCheck.")
    except Exception as e:
        print(f"Error time of attention check question: {e} ->{mturk_id}")

def search_UserExist(mturk_id):

    root_folder = "Maria-binary-choice-Exp2"
    for root, dirs, files in os.walk(root_folder):
        for filename in files:
            if f"{mturk_id}_" in filename:
                return mturk_id
    
    ## if it doesnt find the mturkId in the recorded data then looks at the active participants data
    return user_details_model.search_data(mturkID=mturk_id)