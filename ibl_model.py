import csv
import os
import numpy as np
import random
from pyibl import Agent
from sqlalchemy import and_, func, inspect
from sqlalchemy.exc import SQLAlchemyError
from app import db
from database import UserDetails_Model, UserData_Model, IBLdata_Model,UserBehavior_Model,DynamicThreshold_Model
from pprint import pp
import sys

NOISE = False
DECAY = 0.5
DEFAULT_UTILITY = 30   


class IBL_Model:
    #TRIALS = 100  # fixed parameter by the data
    
    def __init__(self, mturkID, userID, totalTrials, trial, condition, nonStationaryPos, outcome_risky_high):
        self.mturkID = mturkID
        self.userID = userID
        self.trial = trial
        self.condition = condition
        self.nonStationaryPos = nonStationaryPos
        self.outcome_risky_high = outcome_risky_high
        
        self.agent = Agent(f"BT_AB", default_utility=DEFAULT_UTILITY,decay=DECAY, noise=NOISE, default_utility_populates=True)
        #self.agent = Agent(f"BT_AB",decay=DECAY, noise=NOISE, default_utility_populates=True)
        

        self.agent.details = True
        self.agent.reset()
        self.agent.populate('A', 1100)
        self.agent.populate('B', 1100)
        self.TRIALS = totalTrials

        self.experiencedEV_A = {}
        self.experiencedEV_B = {}
        self.experienceOptions = True
        self.lastChoice = "-"
        self.choice = None
        self.BV_A_next = None
        self.BV_B_next = None
    

    def runFitModel(self, userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat):

        #self.agent.trace = True
        parent_folder = "GameData"
        os.makedirs(parent_folder, exist_ok=True)  # Create the GameData parent folder

        if self.experienceOptions:
            

            if self.nonStationaryPos == "Right":
                for i in range(2):
                    self.choice, d = self.agent.choose(['A', 'B'], True)
                    self.agent.respond(userOutcomeStat) if self.choice =='A' else self.agent.respond(userOutcomeNonStat)
                    self.saveIBLBlendingValues(self.choice, userChoice, None, None,None, None, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, self.lastChoice)
                    self.lastChoice = self.choice

                    outcome = userOutcomeStat if self.choice =='A' else userOutcomeNonStat
                    
                    with open(f"{parent_folder}/outputModelUserChoices2.txt", 'a') as file:
                        # Redirect stdout to the file
                        sys.stdout = file

                        data = {'Model Time': f'{self.agent.time}', 'Model Choice': f'{self.choice}', 'User Choice': f'{userChoice}', 'Model Experienced Outcome': f'{outcome}'}

                        # Pretty-print the data to the file
                        pp(data)

                    # Restore stdout to the console
                    sys.stdout = sys.__stdout__

                #self.choice, d = self.agent.choose(['A', 'B'], True)
            else:  # B is in the left side
                for i in range(2):
                    self.choice, d = self.agent.choose(['B', 'A'], True)
                    self.agent.respond(userOutcomeStat) if self.choice =='A' else self.agent.respond(userOutcomeNonStat)
                    self.saveIBLBlendingValues(self.choice, userChoice, None, None,None, None, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, self.lastChoice)
                    self.lastChoice = self.choice


                    outcome = userOutcomeStat if self.choice =='A' else userOutcomeNonStat
                    
                    with open(f"{parent_folder}/outputModelUserChoices2.txt", 'a') as file:
                        # Redirect stdout to the file
                        sys.stdout = file

                        data = {'Model Time': f'{self.agent.time}', 'Model Choice': f'{self.choice}', 'User Choice': f'{userChoice}', 'Model Experienced Outcome': f'{outcome}'}

                        # Pretty-print the data to the file
                        pp(data)

                    # Restore stdout to the console
                    sys.stdout = sys.__stdout__

                #self.choice, d = self.agent.choose(['B', 'A'], True)
            
            self.updateBlendedValues()
            self.experienceOptions = False
            


        else:
            
            

        #print(self.agent.details[-1])


            if self.trial <= self.TRIALS:
                if userChoice == 'A':
                    outcome = userOutcomeStat
                    self.experiencedEV_A[self.trial] = userOutcomeStat
                else:
                    outcome = userOutcomeNonStat
                    self.experiencedEV_B[self.trial] = userOutcomeNonStat

            

                #seeDetailsLastElement = self.agent.details[-1]

                
                # to mimic the behavior of the buttons with the options
                    # sometimes risky being on the rigth button sometimes risky being on the left
                    # A is Risky Stationary and B is Risky Non-Stationary
                if self.nonStationaryPos == "Right":
                    self.choice, d_choice = self.agent.choose(['A', 'B'], True)
                else:  # B is in the left side
                    self.choice, d_choice = self.agent.choose(['B', 'A'], True)
                self.updateBlendedValues()


                pp(self.agent.details)
                print(">>>>>>>>>>>>>>>")

                parent_folder = "GameData"
                os.makedirs(parent_folder, exist_ok=True)  # Create the GameData parent folder
                with open(f"{parent_folder}/outputModelUserChoices2.txt", 'a') as file:
                    # Redirect stdout to the file
                    sys.stdout = file

                    data = {'Model Time': f'{self.agent.time}', 'Model Choice': f'{self.choice}', 'User Choice': f'{userChoice}', 'User Experienced Outcome': f'{outcome}'}

                    # Pretty-print the data to the file
                    pp(data)

                # Restore stdout to the console
                sys.stdout = sys.__stdout__



                if self.choice != userChoice:
                    #modelWasSyncUser = 0
                    self.agent.respond(outcome, userChoice)
                else:
                    #modelWasSyncUser = 1
                    self.agent.respond(outcome)





                ## syncronization needs to be based on the last decision made, 
                # since its based on what the user is seeing regarding the BV
                # 
                if self.lastChoice != userChoice:
                    modelWasSyncUser = 0
                else:
                    modelWasSyncUser = 1





                # Check Expected Value for each option and see if participant choosed the one with higer value or not
                ev_Static = (500*0.5) + (0*0.5)
                ev_NonStatic = (self.outcome_risky_high*0.5) + (0*0.5)

                if ev_Static == ev_NonStatic:  # Safe and Risky had the higher expected value
                    user_max_rate = 1  # regardless of the user choice is always maximizing
                    model_max_rate = 1
                elif ev_Static > ev_NonStatic: # Safe was the higher expected value
                    user_max_rate = 1 if userChoice == 'A' else 0
                    model_max_rate = 1 if self.choice == 'A' else 0
                elif ev_NonStatic > ev_Static:  # Risky was the higher expected value
                    user_max_rate = 1 if userChoice == 'B' else 0
                    model_max_rate = 1 if self.choice == 'B' else 0

                # calculate the experienced expected value of each option in the last 10 trials
                eev_a, eev_b = self.getExperienceExpectedValue()

                self.saveUserData(userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, user_max_rate, eev_a, eev_b)



                if '_DCD_' in self.condition:
                    self.outcome_risky_high -= 10
                elif '_DCI_' in self.condition:
                    self.outcome_risky_high += 10






                self.saveIBLBlendingValues(self.choice, userChoice, modelWasSyncUser, model_max_rate, ev_Static, ev_NonStatic, None, None, None, None, self.lastChoice)






                modelACC_Sync, modelACC_Max, userACC, modelSyncSTD, modelMaxSTD, userSTD = self.calculateACC()
                #print(f"Trial = {self.trial}, Model ACC Sync = {modelACC_Sync}, Model ACC Max = {modelACC_Max}, User ACC = {userACC}")

                if modelACC_Max is not None:
                    self.saveModelAcc(modelACC_Sync, modelACC_Max, modelSyncSTD, modelMaxSTD)
                    self.updateUserData(userACC, userSTD)

                    if '_PDF_' in self.condition:
                        self.saveUserModelThreshold(modelACC_Sync, userSTD, 0.6)
                    else:
                        self.saveUserModelThreshold(modelACC_Sync, userSTD, round(0.6 + userSTD,3))

                self.trial += 1
                self.update_trial_RiskyOutcome_for_mturkID()




                self.lastChoice = self.choice
                    


                if self.trial > 10:
                    parent_folder = "GameData"
                    os.makedirs(parent_folder, exist_ok=True)  # Create the GameData parent folder
                    with open(f"{parent_folder}/output2.txt", 'w') as file:
                        # Redirect stdout to the file
                        sys.stdout = file



                        # Pretty-print the data to the file
                        pp(self.agent.details)

                    # Restore stdout to the console
                    sys.stdout = sys.__stdout__


                if self.trial > self.TRIALS:
                    user_max_choice = self.getUserMaxChoices()
                    user_Behavior = self.add_typeBehavior(self.calculateUserMaximizingValues(user_max_choice, int((self.trial-1)/2)))
                    self.saveBehavior( user_Behavior)
                    self.save_all_data_to_files("")

                





    def runGeneralModel(self, userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat):

        if self.experienceOptions:


            if self.nonStationaryPos == "Right":
                for i in range(2):
                    choice = self.agent.choose(['A', 'B'])
                    self.agent.respond(userOutcomeStat) if choice =='A' else self.agent.respond(userOutcomeNonStat)
                    self.saveIBLBlendingValues(choice, userChoice, None, None,None, None, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, self.lastChoice)
                    self.lastChoice = choice
            else:  # B is in the left side
                for i in range(2):
                    choice = self.agent.choose(['B', 'A'])
                    self.agent.respond(userOutcomeStat) if choice =='A' else self.agent.respond(userOutcomeNonStat)
                    self.saveIBLBlendingValues(choice, userChoice, None, None,None, None, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, self.lastChoice)
                    self.lastChoice = choice

            self.experienceOptions = False

        else:
            if self.trial <= self.TRIALS:

                if userChoice == 'A':
                    self.experiencedEV_A[self.trial] = userOutcomeStat
                else:
                    self.experiencedEV_B[self.trial] = userOutcomeNonStat

                probStat = round(random.random(), 3)
                probNonStat = round(random.random(), 3)

                outcomeStat = 0 if probStat <= 0.5 else 500
                outcomeNonStat = 0 if probNonStat <= 0.5 else self.outcome_risky_high

                # to mimic the behavior of the buttons with the options
                # sometimes risky being on the rigth button sometimes risky being on the left
                # A is Risky Stationary and B is Risky Non-Stationary
            
                if self.nonStationaryPos == "Right":
                    choice, d_choice = self.agent.choose(['A', 'B'], True)
                else:  # B is in the left side
                    choice, d_choice = self.agent.choose(['B', 'A'], True)

                #seeDetailsLastElement = self.agent.details[-1]

                if choice == 'A':
                    self.agent.respond(outcomeStat)
                else:
                    self.agent.respond(outcomeNonStat)

                #if choice != userChoice:
                if self.lastChoice != userChoice:
                    modelWasSyncUser = 0
                else:
                    modelWasSyncUser = 1

                # Check Expected Value for each option and see if participant choosed the one with higer value or not
                ev_Stat = (500*0.5) + (0*0.5)
                ev_NonStat = (self.outcome_risky_high*0.5) + (0*0.5)

                if ev_Stat == ev_NonStat:  # Safe and Risky had the higher expected value
                    user_max_rate = 1  # regardless of the user choice is always maximizing
                    model_max_rate = 1
                elif ev_Stat > ev_NonStat: # Safe was the higher expected value
                    user_max_rate = 1 if userChoice == 'A' else 0
                    model_max_rate = 1 if choice == 'A' else 0
                elif ev_NonStat > ev_Stat:  # Risky was the higher expected value
                    user_max_rate = 1 if userChoice == 'B' else 0
                    model_max_rate = 1 if choice == 'B' else 0

                #self.saveUserData(userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, user_max_rate,None, None)
                
                # calculate the experienced expected value of each option in the last 10 trials
                eev_a, eev_b = self.getExperienceExpectedValue()
                self.saveUserData(userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, user_max_rate, eev_a, eev_b)

                if '_DCD_' in self.condition:
                    self.outcome_risky_high -= 10
                elif '_DCI_' in self.condition:
                    self.outcome_risky_high += 10

                self.saveIBLBlendingValues(choice, userChoice, modelWasSyncUser, model_max_rate, ev_Stat, ev_NonStat, outcomeStat, outcomeNonStat, probStat, probNonStat, self.lastChoice)


                modelACC_Sync, modelACC_Max, userACC, modelSyncSTD, modelMaxSTD, userSTD = self.calculateACC()
                #print(f"Trial = {self.trial}, Model ACC Sync = {modelACC_Sync}, Model ACC Max = {modelACC_Max}, User ACC = {userACC}")

                if modelACC_Max is not None:
                    self.saveModelAcc(modelACC_Sync, modelACC_Max, modelSyncSTD, modelMaxSTD)
                    self.updateUserData(userACC, userSTD)

                    if '_PDF_' in self.condition:
                        self.saveUserModelThreshold(modelACC_Max, userSTD, 0.6)
                    else:
                        self.saveUserModelThreshold(modelACC_Max, userSTD, round(0.6 + userSTD,3))

                self.trial += 1
                self.update_trial_RiskyOutcome_for_mturkID()

                self.lastChoice = choice

                if self.trial > self.TRIALS:
                    user_max_choice = self.getUserMaxChoices()
                    user_Behavior = self.add_typeBehavior(self.calculateUserMaximizingValues(user_max_choice, int((self.trial-1)/2)))
                    self.saveBehavior( user_Behavior)
                    self.save_all_data_to_files("")

    


    def runNO_Model(self, userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat):

        if userChoice != "-":
            if self.trial <= self.TRIALS:

                if userChoice == 'A':
                    self.experiencedEV_A[self.trial] = userOutcomeStat
                else:
                    self.experiencedEV_B[self.trial] = userOutcomeNonStat

                # Check Expected Value for each option and see if participant choosed the one with higer value or not
                ev_Stat = (500*0.5) + (0*0.5)
                ev_NonStat = (self.outcome_risky_high*0.5) + (0*0.5)

                if ev_Stat == ev_NonStat:  # Safe and Risky had the higher expected value
                    user_max_rate = 1  # regardless of the user choice is always maximizing
                elif ev_Stat > ev_NonStat: # Safe was the higher expected value
                    user_max_rate = 1 if userChoice == 'A' else 0
                elif ev_NonStat > ev_Stat:  # Risky was the higher expected value
                    user_max_rate = 1 if userChoice == 'B' else 0
                
                
                # calculate the experienced expected value of each option in the last 10 trials
                eev_a, eev_b = self.getExperienceExpectedValue()
                self.saveUserData(userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, user_max_rate, eev_a, eev_b)


                if '_DCD_' in self.condition:
                    self.outcome_risky_high -= 10
                elif '_DCI_' in self.condition:
                    self.outcome_risky_high += 10

                modelACC_Sync, modelACC_Max, userACC, modelSyncSTD, modelMaxSTD, userSTD = self.calculateACC()
                #print(f"Trial = {self.trial}, Model ACC Sync = {modelACC_Sync}, Model ACC Max = {modelACC_Max}, User ACC = {userACC}")

                if modelACC_Max is not None:
                    self.updateUserData(userACC, userSTD)

                    """if '_PDF_' in self.condition:
                        self.saveUserModelThreshold(modelACC_Max, userSTD, 0.6)
                    else:
                        self.saveUserModelThreshold(modelACC_Max, userSTD, round(0.6 + userSTD,3))
    """
                self.trial += 1
                self.update_trial_RiskyOutcome_for_mturkID()

                if self.trial > self.TRIALS:
                    user_max_choice = self.getUserMaxChoices()
                    user_Behavior = self.add_typeBehavior(self.calculateUserMaximizingValues(user_max_choice, int((self.trial-1)/2)))
                    self.saveBehavior( user_Behavior)
                    self.save_all_data_to_files("")

    def updateBlendedValues(self):
        for details in self.agent.details[-1]:
                op = details[f'BT_AB']
                bv = round(details['blended'], 3)
                if op == "A":
                    self.BV_A_next = bv
                else:
                    self.BV_B_next = bv           

    def saveIBLBlendingValues(self, choice, userChoice, modelWasSyncUser, model_max_rate, ev_Static, ev_NonStatic, statOutcome, nonStatOutcome, probStat, probNonStat, lastChoice):

        for details in self.agent.details[-1]:
                op = details[f'BT_AB']
                bv = round(details['blended'], 3)
                for activation in details['activations']:
                    opOut = activation['attributes'][0][1]  # gets utility
                    bla = round(activation['base_level_activation'], 3)
                    #an = round(activation['activation_noise'], 3)
                    an = 0
                    a = round(activation['activation'], 3)
                    rp = round(activation['retrieval_probability'], 3)

                    self.saveIBLdata(statOutcome,nonStatOutcome,probStat, probNonStat,
                                            choice, userChoice, lastChoice, modelWasSyncUser, model_max_rate, op, opOut, bv,
                                            bla, an, a, rp, ev_Static, ev_NonStatic)
                    

    def getExperienceExpectedValue(self):

        end_trial = self.trial 

        if self.trial < 11:
            start_trial = 1
        else:
            start_trial = self.trial - 9

        ev_a = [value for key, value in self.experiencedEV_A.items() if start_trial <= key <= end_trial]
        ev_b = [value for key, value in self.experiencedEV_B.items() if start_trial <= key <= end_trial]

        eevA = round(round(np.mean(ev_a), 3)) if len(ev_a) > 0 else None
        eevB = round(round(np.mean(ev_b), 3)) if len(ev_b) > 0 else None

        print(f"EEV_A = {ev_a}")
        print(f"EEV_B = {ev_b}")

        return eevA, eevB



    def saveIBLdata(self, StatOutcome, NonStatOutcome, ProbStat,ProbNonStat,
                    ModelChoice, UserChoice, LastChoice, ModelWasSyncUser, ModelChoosedMaxChoice,
                    Option, Outcome, BlendedValue, base_level_activation, activation_noise,
                    activation, retrieval_probability, EV_Stat, EV_NonStat):
        try:
            new_element = IBLdata_Model(
                MturkID=self.mturkID,
                StatOutcome=StatOutcome,
                NonStatOutcome=NonStatOutcome,
                ProbStat=ProbStat,
                ProbNonStat=ProbNonStat,
                Trial=self.trial,
                ModelChoice=ModelChoice,
                UserChoice=UserChoice,
                LastChoice=LastChoice,
                ModelWasSyncUser=ModelWasSyncUser,
                ModelChoosedMaxChoice=ModelChoosedMaxChoice,
                Option=Option,
                Outcome=Outcome,
                BlendedValue=BlendedValue,
                base_level_activation=base_level_activation,
                activation_noise=activation_noise,
                activation=activation,
                retrieval_probability=retrieval_probability,
                EV_Stat=EV_Stat,
                EV_NonStat=EV_NonStat, 
                ModelAcc_Sync=None,
                ModelAcc_Max=None,
                ModelAcc_Sync_STD=None,
                ModelAcc_Max_STD=None
            )
            
            db.session.add(new_element)
            db.session.commit()
            inserted_data = new_element  # The data that was inserted
            #print('IBL Data inserted successfully!')
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            inserted_data = None
            print(f'IBL Data Error: {str(e)}')
        
        


    def calculateACC(self):
        if self.trial > 10: ## trial number starts in 1
            # calculate ACC for the last 10 elements 
            start_trial = self.trial - 9
        else:
            #calculates ACC for the first existing elements 
            start_trial = 1

        end_trial = self.trial 
        modelWasSyncUser = []
        userMaximized = []
        modelChooseMax = []
        unique_trial_model = {}
        #unique_trial_user = {}

        
        # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
        model_values = db.session.query(IBLdata_Model.trial, IBLdata_Model.modelWasSyncUser, 
                                        IBLdata_Model.modelChoosedMaxChoice).filter(
                                            and_(IBLdata_Model.mturkID == self.mturkID, 
                                                    IBLdata_Model.trial >= start_trial, 
                                                    IBLdata_Model.trial <= end_trial)).order_by(
                                                        IBLdata_Model.trial).all()

        if len(model_values) > 0:
            for trial, model_Sync, model_Max in model_values:
                if trial not in unique_trial_model and model_Sync != None:
                    unique_trial_model[trial] = model_Sync
                    #if "NUPIBL_" not in self.condition:
                    modelWasSyncUser.append(model_Sync)
                    modelChooseMax.append(model_Max)
        
        # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
        user_values = db.session.query(UserData_Model.trial, UserData_Model.userChoosedMaxChoice).filter(
                                            and_(UserData_Model.mturkID == self.mturkID, 
                                                    UserData_Model.trial >= start_trial, 
                                                    UserData_Model.trial <= end_trial)).order_by(
                                                        UserData_Model.trial).all()

        for trial, user_Max in user_values:
            #if trial not in unique_trial_user:
                #unique_trial_user[trial] = user_Max
            userMaximized.append(user_Max) 

        #if "NUPIBL_" not in self.condition:


        print(f"modelWasSyncUser = {modelWasSyncUser}")
        print(f"modelChooseMax = {modelChooseMax}")
        print(f"userMaximized = {userMaximized}")

        return round(np.mean(modelWasSyncUser), 3), round(np.mean(modelChooseMax), 3), round(np.mean(userMaximized), 3), round(np.std(modelWasSyncUser), 3),round(np.std(modelChooseMax), 3), round(np.std(userMaximized), 3)
        """ else:
            return None, round(np.mean(modelChooseMax), 3), round(np.mean(userMaximized), 3), None ,round(np.std(modelChooseMax), 3), round(np.std(userMaximized), 3)
 """


    def saveModelAcc(self, modelACC_Sync, modelACC_Max, modelSyncSTD, modelMaxSTD):

        iblData_instances = IBLdata_Model.query.filter(and_(IBLdata_Model.mturkID == self.mturkID, 
                                                            IBLdata_Model.trial == self.trial)).all()

        if iblData_instances:
            try:
                for element in iblData_instances:
                    element.modelAcc_Sync = modelACC_Sync
                    element.modelAcc_Max = modelACC_Max
                    element.modelAcc_Sync_STD = modelSyncSTD
                    element.modelAcc_Max_STD = modelMaxSTD
                
                db.session.commit()  # Commit the change to the database
                #print("Model ACC updated successfully!")
            except SQLAlchemyError as e:
                db.session.rollback()  # Rollback the transaction in case of an error
                print(f"Error updating model ACC: {str(e)}")
        else:
            print(f"No data found with mturkID: {self.mturkID} and trial: {self.trial}")

    def updateUserData(self, userACC, userSTD):
        userData_instances = UserData_Model.query.filter(and_(UserData_Model.mturkID == self.mturkID, 
                                                            UserData_Model.trial == self.trial)).all()

        if userData_instances:
            try:
                for element in userData_instances:
                    element.userAcc = userACC
                    element.userAcc_STD = userSTD
                
                db.session.commit()  # Commit the change to the database
                #print("User ACC updated successfully!")
            except SQLAlchemyError as e:
                db.session.rollback()  # Rollback the transaction in case of an error
                print(f"Error updating user ACC: {str(e)}")
        else:
            print(f"No data found with mturkID: {self.mturkID} and trial: {self.trial}")

    def saveUserData(self,UserChoice,StatOutcome,NonStatOutcome,ProbStat,ProbNonStat,UserMaxRate,eeva, eevb):
        try:
            new_element = UserData_Model(
                MturkID=self.mturkID,
                Trial=self.trial,
                UserChoice=UserChoice, 
                StatOutcome=StatOutcome, 
                NonStatOutcome=NonStatOutcome, 
                ProbStat=ProbStat, 
                ProbNonStat=ProbNonStat, 
                UserChoosedMaxChoice=UserMaxRate, 
                UserAcc=None, 
                UserAcc_STD=None,
                EEV_A=eeva,
                EEV_B=eevb
            )
            
            db.session.add(new_element)
            db.session.commit()
            inserted_data = new_element  # The data that was inserted
            #print('User Data inserted successfully!')
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            inserted_data = None
            print(f'Error updating user data per round: {str(e)}')
        

    def saveUserModelThreshold(self, model_acc, user_acc_std, threshold):
        try:
            new_element = DynamicThreshold_Model(
                MturkID=self.mturkID,
                Trial=self.trial,
                Model_Acc=model_acc,
                Participant_Std=user_acc_std,
                Threshold=threshold)

            db.session.add(new_element)
            db.session.commit()
            inserted_data = new_element  # The data that was inserted
            #print('Data inserted successfully!')
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            inserted_data = None
            print(f'Error: {str(e)}')

    def update_trial_RiskyOutcome_for_mturkID(self):
        # Retrieve the UserDetails_Model instance for the given mturkID
        user_detail_instance = UserDetails_Model.query.filter_by(mturkID=self.mturkID).first()

        if user_detail_instance:
            # Update the trial attribute with the new trial number
            user_detail_instance.trialModel = self.trial
            user_detail_instance.outcome_risky_high = self.outcome_risky_high

            try:
                db.session.commit()  # Commit the change to the database
                #print("Trial number and outcome high updated successfully!")
            except SQLAlchemyError as e:
                db.session.rollback()  # Rollback the transaction in case of an error
                print(f"Error updating trial number and outcome high: {str(e)}")
        else:
            print(f"No user found with mturkID: {self.mturkID}")

    def getUserMaxChoices(self):
        
        user_max_choices = []
        unique_trial_user_max_choices = {}

        # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
        user_max_choices_values = db.session.query(UserData_Model.trial, 
                                                   UserData_Model.userChoosedMaxChoice).filter(
                                                       UserData_Model.mturkID == self.mturkID).order_by(
                                                           UserData_Model.trial).all()

        for trial, user_max in user_max_choices_values:
            if trial not in unique_trial_user_max_choices:
                unique_trial_user_max_choices[trial] = user_max
                user_max_choices.append(user_max)
                #print(f"Mturk ID: {mturk_id}, Trial: {trial}, User Max Choices: {user_max_choices}")
        
        return user_max_choices

    def calculateUserMaximizingValues(self,dataMaxValues, half):
        # Split the data into first half and second half
        first_half_data = np.array(dataMaxValues)[:half]
        second_half_data = np.array(dataMaxValues)[half:]

        # Calculate the mean in the first half
        first_half_means = round(np.mean(first_half_data), 3)

        # Calculate the mean in the second half
        second_half_means = round(np.mean(second_half_data), 3)


        #print(f"Average of the first {half} elements: {first_half_means}")
        #print(f"Average of the last {half} elements: {second_half_means}")

        merged_array = [first_half_means, second_half_means]

        return merged_array

    def add_typeBehavior(self,data_max):
            if data_max[0] > 0.5 and data_max[1] > 0.5:
                data_max.append("Agile")
            elif data_max[0] > 0.5 and data_max[1] <= 0.5:
                data_max.append("Rigid")
            elif data_max[0] <= 0.5 and data_max[1] > 0.5:
                data_max.append("Fortunate")
            else:
                data_max.append("Clumsy")
            return data_max

    def saveBehavior(self, userbehavior):
        try:
            # Create a new UserBehavior_Model instance
            new_behavior = UserBehavior_Model(
                mturkID=self.mturkID,
                max_before=userbehavior[0],
                max_after=userbehavior[1],
                type_behavior=userbehavior[2]
            )

            db.session.add(new_behavior)
            db.session.commit()

            #print("New behavior added successfully!")
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            print(f"Error adding new behavior: {str(e)}")


    def save_all_data_to_files(self, excluded):
        try:
            user_details = UserDetails_Model.query.filter_by(mturkID=self.mturkID).all()
            user_acc = db.session.query(UserData_Model, UserDetails_Model.condition, 
                                        UserDetails_Model.participantID).\
            join(UserDetails_Model, UserData_Model.mturkID == UserDetails_Model.mturkID).\
            filter(UserData_Model.mturkID == self.mturkID).all()
            
            ibl_data = db.session.query(IBLdata_Model, UserDetails_Model.condition, 
                                        UserDetails_Model.participantID).\
            join(UserDetails_Model, IBLdata_Model.mturkID == UserDetails_Model.mturkID).\
            filter(IBLdata_Model.mturkID == self.mturkID).all()
            
            behavior_data = db.session.query(UserBehavior_Model, UserDetails_Model.condition, 
                                             UserDetails_Model.participantID).\
            join(UserDetails_Model, UserBehavior_Model.mturkID == UserDetails_Model.mturkID).\
            filter(UserBehavior_Model.mturkID == self.mturkID).all()

            threshold_data = db.session.query(DynamicThreshold_Model, UserDetails_Model.condition, 
                                              UserDetails_Model.participantID).\
            join(UserDetails_Model, DynamicThreshold_Model.mturkID == UserDetails_Model.mturkID).\
            filter(DynamicThreshold_Model.mturkID == self.mturkID).all()




            ##### search in browser for http://ddmlab.com/binarytask-data-115059342522/



            parent_folder = "/var/www/html/binarytask-data-115059342522"
            #parent_folder = "GameData"
            os.makedirs(parent_folder, exist_ok=True)  # Create the GameData parent folder

            if excluded == "excluded":
                parent_folder_condition = os.path.join(parent_folder, "ExcludedParticipants")
            else:
                parent_folder_condition = os.path.join(parent_folder, user_details[0].condition)
            
            os.makedirs(parent_folder_condition, exist_ok=True)

            data_folders = ["User_Details", "User_Data", "IBL_Data", "User_Behavior", "Dynamic_Threshold"]

            for folder in data_folders:
                folder_path = os.path.join(parent_folder_condition, folder)
                os.makedirs(folder_path, exist_ok=True)

            with open(f"{parent_folder_condition}/User_Details/{self.mturkID}_user_details.csv", "w", 
                      newline='') as fileUser:
                writer = csv.writer(fileUser)
                model_fields = inspect(UserDetails_Model).columns.keys()
                writer.writerow(model_fields)  # Write headers
                datetime_field_name = 'datetime'
                for data_entry in user_details:
                    participantID = data_entry.participantID
                    #row = [getattr(data_entry, field) for field in model_fields]
                    row = [getattr(data_entry, field).strftime('%Y-%m-%d %H:%M:%S')
                                    if field == datetime_field_name
                                    else getattr(data_entry, field)
                                    for field in model_fields]
                    writer.writerow(row)
            
            self.writeOnFile(f"{parent_folder_condition}/User_Data/{participantID}_user_data.csv", 
                             UserData_Model.__table__.columns, user_acc)
            self.writeOnFile(f"{parent_folder_condition}/IBL_Data/{participantID}_ibl_data.csv", 
                             IBLdata_Model.__table__.columns, ibl_data)
            self.writeOnFile(f"{parent_folder_condition}/User_Behavior/{participantID}_user_behavior_data.csv", 
                             UserBehavior_Model.__table__.columns, behavior_data)
            self.writeOnFile(f"{parent_folder_condition}/Dynamic_Threshold/{participantID}_threshold_data.csv", 
                             DynamicThreshold_Model.__table__.columns, threshold_data)

            
            print(f"\nAll data saved to CSV files for {self.mturkID}")
        except Exception as e:
            print(f"Error saving data: {e}")

    def writeOnFile(self,path, table, data):
        try:
            with open(path, "w", newline='') as file:
                    writer = csv.writer(file)
                    model_fields = [column.key for column in table if column.key not in ['mturkID', 'id']]
                    writer.writerow(['participantID', 'condition'] + model_fields)  # Write headers
                    datetime_field_name = 'datetime'
                    for data_entry, condition, participantID in data:
                        #row = [participantID, condition] + [getattr(data_entry, field) for field in model_fields]
                        row = [participantID, condition] + [getattr(data_entry, field).strftime('%Y-%m-%d %H:%M:%S')
                                    if field == datetime_field_name
                                    else getattr(data_entry, field)
                                    for field in model_fields]
                        writer.writerow(row)
        except Exception as e:
            print(f"Error saving data: {e}")
