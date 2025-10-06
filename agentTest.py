import csv
import os
import numpy as np
import random
from pyibl import Agent
#from database import UserDetails_Model, UserData_Model, IBLdata_Model,UserBehavior_Model,DynamicThreshold_Model,RMSE_Model
from pprint import pp
import sys


from app import user_details_model, user_data_model, ibl_data_model,dynamic_threshold_data_model, fitting_data_model, user_behavior_data_model



NOISE = False
#DECAY = 0.5
DEFAULT_UTILITY = 35   


class IBL_Model:
    #TRIALS = 100  # fixed parameter by the data
    
    def __init__(self, mturkID, userID, totalTrials, block, trial, condition, nonStationaryPos, outcome_risky_high, decayValue, noiseValue, tracing):


        self.mturkID = mturkID
        self.userID = userID
        self.block = block
        self.trial = trial
        self.condition = condition
        self.nonStationaryPos = nonStationaryPos
        self.outcome_risky_high = outcome_risky_high
        self.tracing = tracing
        
        self.agent = Agent(f"BT_AB", default_utility=DEFAULT_UTILITY,decay=decayValue, noise=noiseValue, default_utility_populates=True)     

        self.agent.details = True
        self.agent.aggregate_details = True
        self.agent.reset()

        #self.agent.trace = True
    
        self.TRIALS = totalTrials

        self.experiencedEV_A = {}
        self.experiencedEV_B = {}
        #self.experienceOptions = True
        self.lastChoiceModel = "-"
        self.choiceModel = None

        self.lastChoiceUser = "-"

        if "_DCI" in self.condition:
            self.agent.populate('A', 125)
            self.agent.populate('B', 125)

        else:## Decreasing Condition DCD
            self.agent.populate('A', 625)
            self.agent.populate('B', 625)

    


    def runModel(self, userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat):

        #self.agent.trace = True
        
        if self.trial <= self.TRIALS:

            if self.trial == -1:
                experiencedChoicesInc = ['A', 'B']
                experiencedChoicesDec = ['B', 'A']

                print("")
                print("<<<< Model Experiences LOW outcomes >>>>")

                for i in range(2):

                    if self.nonStationaryPos == "Right":
                        #self.choice = self.agent.choose(['A', 'B'])
                        self.choice, blended_choice = self.agent.choose(['A', 'B'], True)
                        if "_DCI" in self.condition:
                            self.agent.respond(0, experiencedChoicesInc[i])
                        else:
                            self.agent.respond(0, experiencedChoicesDec[i])

                    else:  # B is in the left side
                        #self.choice = self.agent.choose(['B', 'A'])
                        self.choice, blended_choice = self.agent.choose(['B', 'A'], True)
                        if "_DCI" in self.condition:
                            self.agent.respond(0, experiencedChoicesInc[i])
                        else:
                            self.agent.respond(0, experiencedChoicesDec[i])
                    

                    for details in blended_choice:
                        op = details['choice']
                        if op == 'A':
                            blend_A = round(details['blended_value'], 3)
                        else:
                            blend_B = round(details['blended_value'], 3)

                    print("<<<< Reinforced Instance:", experiencedChoicesInc[i], "With 0 outcome.")
                    print("<<<< Blended Value A:", blend_A)
                    print("<<<< Blended Value B:", blend_B)


                    self.trial += 1

            if self.tracing and self.trial == 1:
                print("")
                print("<<<< Start Tracing >>>>")

            if userChoice == 'A':
                outcome = userOutcomeStat
                self.experiencedEV_A[self.trial] = userOutcomeStat
            else:
                outcome = userOutcomeNonStat
                self.experiencedEV_B[self.trial] = userOutcomeNonStat

            # to mimic the behavior of the buttons with the options
                # sometimes risky being on the rigth button sometimes risky being on the left
                # A is Risky Stationary and B is Risky Non-Stationary
            if self.nonStationaryPos == "Right":
                self.choiceModel, d_choice = self.agent.choose(['A', 'B'], True)
            else:  # B is in the left side
                self.choiceModel, d_choice = self.agent.choose(['B', 'A'], True)


            for details in d_choice:
                op = details['choice']
                if op == 'A':
                    bl_A = round(details['blended_value'], 3)
                else:
                    bl_B = round(details['blended_value'], 3)


            if self.trial > 1:
                model_AltRate = 1 if self.lastChoiceModel != self.choiceModel else 0
                user_AltRate = 1 if self.lastChoiceUser != userChoice else 0
            else:
                model_AltRate = None
                user_AltRate = None

            if self.choiceModel != userChoice:
                modelWasSyncUser = 0
                if self.tracing:
                    self.agent.respond(outcome, userChoice)
                    experiencedInstance = userChoice
            else:
                modelWasSyncUser = 1
                if self.tracing:
                    self.agent.respond(outcome)
                    experiencedInstance = userChoice

            if not self.tracing:
                experiencedInstance = self.choiceModel
                if self.choiceModel == 'A':
                    self.agent.respond(userOutcomeStat)
                    outcome = userOutcomeStat
                else:
                    self.agent.respond(userOutcomeNonStat)
                    outcome = userOutcomeNonStat


            # Check Expected Value for each option and see if participant choosed the one with higer value or not
            ev_Static = (500*0.5) + (0*0.5)
            ev_NonStatic = (self.outcome_risky_high*0.5) + (0*0.5)

            if ev_Static == ev_NonStatic:  # Safe and Risky had the higher expected value
                user_max_rate = 1  # regardless of the user choice is always maximizing
                model_max_rate = 1
            elif ev_Static > ev_NonStatic: # Safe was the higher expected value
                user_max_rate = 1 if userChoice == 'A' else 0
                model_max_rate = 1 if self.choiceModel == 'A' else 0
            elif ev_NonStatic > ev_Static:  # Risky was the higher expected value
                user_max_rate = 1 if userChoice == 'B' else 0
                model_max_rate = 1 if self.choiceModel == 'B' else 0

            #calculate the experienced expected value of each option in the last 10 trials
            eev_a, eev_b = self.getExperienceExpectedValue()

            self.saveUserData(userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, user_max_rate, user_AltRate,eev_a, eev_b)



            if '_DCD' in self.condition:
                self.outcome_risky_high -= 10
            elif '_DCI' in self.condition:
                self.outcome_risky_high += 10



 
            self.saveIBLdata(userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat,
                                self.choiceModel, userChoice, modelWasSyncUser, model_max_rate, 
                                model_AltRate, ev_Static, ev_NonStatic, bl_A, bl_B)


            modelACC_Sync, modelACC_Max, userACC, modelSyncSTD, modelMaxSTD, userSTD = self.calculateACC()

            if modelACC_Max != None:
                self.saveModelAcc(modelACC_Sync, modelACC_Max, modelSyncSTD, modelMaxSTD)
                self.updateUserData(userACC, userSTD)



            print("")
            print("<<<< Trial",self.trial, ">>>>")
            print("<<<< Model Choice:", self.choiceModel, " Reinforced Instance:", experiencedInstance, " With",outcome,"outcome.")
            print("<<<< Blended Value A:", float(bl_A))
            print("<<<< Blended Value B:", float(bl_B)) 





            self.trial += 1
            self.update_trial_RiskyOutcome_for_mturkID()


            self.lastChoiceModel = self.choiceModel
            self.lastChoiceUser = userChoice

            return self.choiceModel, float(bl_A), float(bl_B)
        
    

    def getExperienceExpectedValue(self):

        end_trial = self.trial 

        if self.trial > 10:
            start_trial = self.trial - 9
        else:
            start_trial = 1

        ev_a = [value for key, value in self.experiencedEV_A.items() if start_trial <= key <= end_trial]
        ev_b = [value for key, value in self.experiencedEV_B.items() if start_trial <= key <= end_trial]

        #eevA = round(round(np.mean(ev_a), 3)) if len(ev_a) > 0 else None
        #eevB = round(round(np.mean(ev_b), 3)) if len(ev_b) > 0 else None

        eevA = round(np.sum(ev_a)/10, 3) if len(ev_a) > 0 else None
        eevB = round(np.sum(ev_b)/10, 3) if len(ev_b) > 0 else None
        
        #print(f"EEV_A = {ev_a}")
        #print(f"EEV_B = {ev_b}")

        return eevA, eevB


    def saveIBLdata(self, StatOutcome, NonStatOutcome, ProbStat,ProbNonStat,
                    ModelChoice, UserChoice, ModelWasSyncUser, ModelChoosedMaxChoice,ModeAltRate,
                    EV_Stat, EV_NonStat, BL_A, BL_B):
        try:
            new_element = {
                'StatOutcome':StatOutcome,
                'NonStatOutcome':NonStatOutcome,
                'ProbStat':ProbStat,
                'ProbNonStat':ProbNonStat,
                'Block':self.block,
                'Trial':self.trial,

                'AgentTime':self.agent.time,

                'ModelChoice':ModelChoice,
                'UserChoice':UserChoice,
                'ModelWasSyncUser':ModelWasSyncUser,
                'ModelChoosedMaxChoice':ModelChoosedMaxChoice,

                'ModelAltRate':ModeAltRate,

                # Option=Option,
                # Outcome=Outcome,
                # BlendedValue=BlendedValue,
                # base_level_activation=base_level_activation,
                # activation_noise=activation_noise,
                # activation=activation,
                # retrieval_probability=retrieval_probability,

                'EV_Stat':EV_Stat,
                'EV_NonStat':EV_NonStat, 
                'ModelAcc_Sync':None,
                'ModelAcc_Max':None,
                'ModelAcc_Sync_STD':None,
                'ModelAcc_Max_STD':None,
                'BL_A':BL_A,
                'BL_B':BL_B,
                'Decay_Value':self.agent.decay
            }

            ibl_data_model.insert_data(mturkID=self.mturkID, block_trial=f'{self.block}_{self.trial}', data=new_element)
            
            
            #print('IBL Data inserted successfully!')
        except Exception as e:
            print(f'IBL Data Error: {str(e)} ->{self.mturkID}')
         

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
        model_values = ibl_data_model.search_data_StartEnd(mturkID=self.mturkID, block_trial_start=f'{self.block}_{start_trial}', block_trial_end=f'{self.block}_{end_trial}')
        
        if model_values is not None:
            for trial_block, data in model_values.items():
                trial = data.get('Trial', None)
                model_Sync = data.get('ModelWasSyncUser', None)
                model_Max = data.get('ModelChoosedMaxChoice', None)


                if trial not in unique_trial_model and model_Sync != None:
                    unique_trial_model[trial] = model_Sync
                    #if "NUPIBL_" not in self.condition:
                    modelWasSyncUser.append(model_Sync)
                    modelChooseMax.append(model_Max)
        
        # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
        user_values = user_data_model.search_data_StartEnd(mturkID=self.mturkID, block_trial_start=f'{self.block}_{start_trial}', block_trial_end=f'{self.block}_{end_trial}')
        
        for trial_block, data in user_values.items():
            #if trial not in unique_trial_user:
            trial = data.get('Trial', None)
            user_Max = data.get('UserChoosedMaxChoice', None)

            if user_Max != None:
                userMaximized.append(user_Max) 


        # print(f"modelWasSyncUser = {modelWasSyncUser} ->{self.mturkID}")
        # print(f"modelChooseMax = {modelChooseMax} ->{self.mturkID}")
        # print(f"userMaximized = {userMaximized} ->{self.mturkID}")

        avg_modelWasSyncUser = round(np.mean(modelWasSyncUser), 3) if len(modelWasSyncUser) > 0 else None
        avg_modelChooseMax =round(np.mean(modelChooseMax), 3) if len(modelChooseMax) > 0 else None
        avg_userMaximized =round(np.mean(userMaximized), 3) if len(userMaximized) > 0 else None
        std_modelWasSyncUser =round(np.std(modelWasSyncUser), 3) if len(modelWasSyncUser) > 0 else None
        std_modelChooseMax =round(np.std(modelChooseMax), 3) if len(modelChooseMax) > 0 else None
        std_userMaximized =round(np.std(userMaximized), 3) if len(userMaximized) > 0 else None


        return avg_modelWasSyncUser, avg_modelChooseMax, avg_userMaximized, std_modelWasSyncUser, std_modelChooseMax, std_userMaximized



    def saveModelAcc(self, modelACC_Sync, modelACC_Max, modelSyncSTD, modelMaxSTD):

        element = {
                'ModelAcc_Sync':modelACC_Sync,
                'ModelAcc_Max':modelACC_Max,
                'ModelAcc_Sync_STD':modelSyncSTD,
                'ModelAcc_Max_STD':modelMaxSTD,
            }
        
        ibl_data_model.update_data(mturkID=self.mturkID, block_trial=f'{self.block}_{self.trial}', new_data=element)


    def updateUserData(self, userACC, userSTD):

        element = {
            'UserAcc':userACC, 
            'UserAcc_STD':userSTD
        }
        
        user_data_model.update_data(mturkID=self.mturkID, block_trial=f'{self.block}_{self.trial}', new_data=element)

    def saveUserData(self,UserChoice,StatOutcome,NonStatOutcome,ProbStat,ProbNonStat,UserMaxRate,UserAltRate,eeva, eevb):
        try:
            new_element = {
                'Block':self.block,
                'Trial':self.trial,
                'UserChoice':UserChoice, 
                'StatOutcome':StatOutcome, 
                'NonStatOutcome':NonStatOutcome, 
                'ProbStat':ProbStat, 
                'ProbNonStat':ProbNonStat, 
                'UserChoosedMaxChoice':UserMaxRate,
                'UserAltRate':UserAltRate, 
                'UserAcc':None, 
                'UserAcc_STD':None,
                'EEV_A':eeva,
                'EEV_B':eevb
                
            }
            
            user_data_model.insert_data(mturkID=self.mturkID, block_trial=f'{self.block}_{self.trial}', data=new_element)
            #print('User Data inserted successfully!')
        except Exception as e:
            print(f'Error updating user data per round: {str(e)} ->{self.mturkID}')
          
        
    def update_trial_RiskyOutcome_for_mturkID(self):
        # Retrieve the UserDetails_Model instance for the given mturkID

        user_data = {
            'Outcome_risky_high':self.outcome_risky_high,
            'TrialModel':self.trial,
        }

        user_details_model.update_data(mturkID=self.mturkID, new_data=user_data)











    def save_all_data_to_files(self, folderSave):
        try:
         
            parent_folder = "Maria-binary-choice-Exp2"
            os.makedirs(parent_folder, exist_ok=True)  # Create the Main parent folder

            parent_folder_condition = os.path.join(parent_folder, self.condition, folderSave)
            
            os.makedirs(parent_folder_condition, exist_ok=True)

            folder_path = os.path.join(parent_folder_condition, "IBL_Data")
            os.makedirs(folder_path, exist_ok=True)
            

            participantID = 'user_id'
            if participantID != '':
                ibl_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/IBL_Data/{participantID}_ibl_data.csv",participant_ID=participantID, condition=self.condition)    
            else:
                print(f"Error saving data no participantID information: ->{self.mturkID}")
        except Exception as e:
            print(f"Error saving data: {e} ->{self.mturkID}")
                    

    """ def writeOnFile(self,path, table, data):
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
            print(f"Error saving data: {e} ->{self.mturkID}") """
    





def PurePredictionsModel(TRIALS, block, condition, nonStationaryPos, outcome_risky_high):
    
    ########### BEGIN Pure Prediction Model ###########
    
    ## When creating the model we automaticaly add the Prepopulate instances as below
    ## A and B with 125 outcome when in Increasing condition
    ## A and B with 625 outcome when in Decreasing condition
    agent_IBL = IBL_Model(mturkID="mturk_id", userID="user_id", totalTrials=TRIALS, block=block, trial=1, 
                          condition=condition, nonStationaryPos=nonStationaryPos, 
                          outcome_risky_high=outcome_risky_high, 
                          decayValue=0.5, noiseValue=0.25, tracing=False)
    print("")
    print("<<<< PrePopulate A: 125")
    print("<<<< PrePopulate B: 125")

    agent_IBL.runModel("A", 500, 10, 0.5, 0.5) ## Trial 1
    agent_IBL.runModel("A", 0, 20, 0.5, 0.5) ## Trial 2
    agent_IBL.runModel("A", 500, 0, 0.5, 0.5) ## Trial 3
    agent_IBL.runModel("A", 0, 40, 0.5, 0.5) ## Trial 4
    agent_IBL.runModel("A", 500, 50, 0.5, 0.5) ## Trial 5
    agent_IBL.runModel("A", 0, 0, 0.5, 0.5) ## Trial 6


    agent_IBL.save_all_data_to_files("PurePredictions")
    ########### END Pure Prediction Model ###########


def ModelTracing (TRIALS, block, condition, nonStationaryPos, outcome_risky_high):

    ########### BEGIN Model-Tracing ###########

    ## When creating the model we automaticaly add the Prepopulate instances as below
    ## A and B with 125 outcome when in Increasing condition
    ## A and B with 625 outcome when in Decreasing condition
    agent_IBL = IBL_Model(mturkID="mturk_id", userID="user_id", totalTrials=TRIALS, block=block, trial=-1, 
                          condition=condition, nonStationaryPos=nonStationaryPos, 
                          outcome_risky_high=outcome_risky_high, 
                          decayValue=0.5, noiseValue=False, tracing=True)
    print("")
    print("<<<< PrePopulate A: 125")
    print("<<<< PrePopulate B: 125")

    agent_IBL.runModel("B", 0, 0, 0.5, 0.5) ## Trial 1
    agent_IBL.runModel("B", 500, 20, 0.5, 0.5) ## Trial 2
    agent_IBL.runModel("A", 0, 30, 0.5, 0.5) ## Trial 3
    agent_IBL.runModel("A", 500, 40, 0.5, 0.5) ## Trial 4
    agent_IBL.runModel("B", 500, 50, 0.5, 0.5) ## Trial 5
    agent_IBL.runModel("A", 0, 0, 0.5, 0.5) ## Trial 6

    agent_IBL.save_all_data_to_files("Tracing")

    ########### END Model-Tracing ###########

if __name__ == '__main__':

    TRIALS = 100
    condition = "_DCI"
    nonStationaryPos = 'Left'
    block = 1
    outcome_risky_high = 10 if '_DCI' in condition else 1000
    
    ## Table 1 Results
    #PurePredictionsModel(TRIALS, block, condition, nonStationaryPos, outcome_risky_high)


    ## Table 2 Results
    ModelTracing (TRIALS, block, condition, nonStationaryPos, outcome_risky_high)

    