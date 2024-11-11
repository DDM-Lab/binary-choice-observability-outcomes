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
DEFAULT_UTILITY = 30   


class IBL_Model:
    #TRIALS = 100  # fixed parameter by the data
    
    def __init__(self, mturkID, userID, totalTrials, block, trial, condition, nonStationaryPos, outcome_risky_high, decayValue):


        self.mturkID = mturkID
        self.userID = userID
        self.block = block
        self.trial = trial
        self.condition = condition
        self.nonStationaryPos = nonStationaryPos
        self.outcome_risky_high = outcome_risky_high
        
        self.agent = Agent(f"BT_AB", default_utility=DEFAULT_UTILITY,decay=decayValue, noise=NOISE, default_utility_populates=True)     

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

        """ self.BV_A_next = None
        self.BV_B_next = None """
    
    def prepopulateAgent(self, userDecisions):
        for decision in userDecisions:
            trial = decision[0]
            userdecision = decision[1]
            outcomedecision = decision[2] if userdecision == 'A' else decision[3]
            self.agent.populate(userdecision, outcomedecision)

    def runModel(self, userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat):

        #self.agent.trace = True
        
        if self.trial <= self.TRIALS:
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
                self.agent.respond(outcome, userChoice)
            else:
                modelWasSyncUser = 1
                self.agent.respond(outcome)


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

            # calculate the experienced expected value of each option in the last 10 trials
            eev_a, eev_b = self.getExperienceExpectedValue()

            self.saveUserData(userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, user_max_rate, user_AltRate,eev_a, eev_b)



            if 'DCD_' in self.condition:
                self.outcome_risky_high -= 10
            elif 'DCI_' in self.condition:
                self.outcome_risky_high += 10



 
            #if "NUPIBL_" not in self.condition:## tracing the user
                #self.saveIBLBlendingValues(self.choice, userChoice, modelWasSyncUser, model_max_rate, model_AltRate, ev_Static, ev_NonStatic, None, None, None, None)
            self.saveIBLdata(None, None, None, None,
                                self.choiceModel, userChoice, modelWasSyncUser, model_max_rate, 
                                model_AltRate, ev_Static, ev_NonStatic, bl_A, bl_B)
            """ else:## general model
                #self.saveIBLBlendingValues(self.choice, userChoice, modelWasSyncUser, model_max_rate, model_AltRate, ev_Static, ev_NonStatic, outcomeStat, outcomeNonStat, probStat, probNonStat)
                self.saveIBLdata(outcomeStat,outcomeNonStat,probStat, probNonStat,
                                            self.choice, userChoice, modelWasSyncUser, model_max_rate, 
                                            model_AltRate, ev_Static, ev_NonStatic) """




            modelACC_Sync, modelACC_Max, userACC, modelSyncSTD, modelMaxSTD, userSTD = self.calculateACC()

            if modelACC_Max != None:
                self.saveModelAcc(modelACC_Sync, modelACC_Max, modelSyncSTD, modelMaxSTD)
                self.updateUserData(userACC, userSTD)

                if modelACC_Max > userACC and modelWasSyncUser == 0:
                    self.saveUserModelThreshold(modelACC_Max, userACC)

            self.trial += 1
            self.update_trial_RiskyOutcome_for_mturkID()


            self.lastChoiceModel = self.choiceModel
            self.lastChoiceUser = userChoice

            if self.trial > self.TRIALS:
                user_max_choice = self.getUserMaxChoices()
                user_Behavior = self.add_typeBehavior(self.calculateUserMaximizingValues(user_max_choice, int((self.trial-1)/2)))
                self.saveBehavior(user_Behavior)
                if self.block == 2:
                    self.save_all_data_to_files("")
            
            
            return bl_A, bl_B
        
    def runNO_Model(self, userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat):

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
            
            

            if self.trial > 1:
                user_AltRate = 1 if self.lastChoiceUser != userChoice else 0
            else:
                user_AltRate = None

            # calculate the experienced expected value of each option in the last 10 trials
            eev_a, eev_b = self.getExperienceExpectedValue()
            self.saveUserData(userChoice, userOutcomeStat, userOutcomeNonStat, userProbStat, userProbNonStat, user_max_rate, user_AltRate, eev_a, eev_b)


            if (self.block == 1 and '_DCD' in self.condition) or (self.block == 2 and 'DCD_' in self.condition):
                self.outcome_risky_high -= 10
            elif (self.block == 1 and '_DCI' in self.condition) or (self.block == 2 and 'DCI_' in self.condition):
                self.outcome_risky_high += 10

            modelACC_Sync, modelACC_Max, userACC, modelSyncSTD, modelMaxSTD, userSTD = self.calculateACC()
            #print(f"Trial = {self.trial}, Model ACC Sync = {modelACC_Sync}, Model ACC Max = {modelACC_Max}, User ACC = {userACC}")

            if userACC != None:
                self.updateUserData(userACC, userSTD)

                ## When the user is in a condition that needs to receive recommendation all the time after trial 10 in Block 2
                if self.block == 2 and 'All_' in self.condition:
                    self.saveUserModelThreshold(userACC, userACC)



            self.trial += 1
            self.update_trial_RiskyOutcome_for_mturkID()

            self.lastChoiceUser = userChoice

            if self.trial > self.TRIALS:
                user_max_choice = self.getUserMaxChoices()

                user_Behavior = self.add_typeBehavior(self.calculateUserMaximizingValues(user_max_choice, int((self.trial-1)/2)))
                self.saveBehavior(user_Behavior)

                
                if self.block == 2 and 'All_' in self.condition:
                    self.save_all_data_to_files("")
            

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

        #if "NUPIBL_" not in self.condition:


        print(f"modelWasSyncUser = {modelWasSyncUser} ->{self.mturkID}")
        print(f"modelChooseMax = {modelChooseMax} ->{self.mturkID}")
        print(f"userMaximized = {userMaximized} ->{self.mturkID}")

        avg_modelWasSyncUser = round(np.mean(modelWasSyncUser), 3) if len(modelWasSyncUser) > 0 else None
        avg_modelChooseMax =round(np.mean(modelChooseMax), 3) if len(modelChooseMax) > 0 else None
        avg_userMaximized =round(np.mean(userMaximized), 3) if len(userMaximized) > 0 else None
        std_modelWasSyncUser =round(np.std(modelWasSyncUser), 3) if len(modelWasSyncUser) > 0 else None
        std_modelChooseMax =round(np.std(modelChooseMax), 3) if len(modelChooseMax) > 0 else None
        std_userMaximized =round(np.std(userMaximized), 3) if len(userMaximized) > 0 else None


        return avg_modelWasSyncUser, avg_modelChooseMax, avg_userMaximized, std_modelWasSyncUser, std_modelChooseMax, std_userMaximized
        #return round(np.mean(modelWasSyncUser), 3), round(np.mean(modelChooseMax), 3), round(np.mean(userMaximized), 3), round(np.std(modelWasSyncUser), 3),round(np.std(modelChooseMax), 3), round(np.std(userMaximized), 3)
        """ else:
            return None, round(np.mean(modelChooseMax), 3), round(np.mean(userMaximized), 3), None ,round(np.std(modelChooseMax), 3), round(np.std(userMaximized), 3)
 """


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
          

    def saveUserModelThreshold(self, model_acc, user_acc):
        try:
            new_element = {
                'Block':self.block,
                'Trial':self.trial,
                'Model_Acc':model_acc,
                'User_Acc':user_acc
                }

            dynamic_threshold_data_model.insert_data(mturkID=self.mturkID, block_trial=f'{self.block}_{self.trial}', data=new_element)
            #print('Data inserted successfully!')
        except Exception as e:
            print(f'Error: {str(e)} ->{self.mturkID}')
        
    def update_trial_RiskyOutcome_for_mturkID(self):
        # Retrieve the UserDetails_Model instance for the given mturkID

        user_data = {
            'Outcome_risky_high':self.outcome_risky_high,
            'TrialModel':self.trial,
        }

        user_details_model.update_data(mturkID=self.mturkID, new_data=user_data)


    def getUserMaxChoices(self):
        
        user_max_choices = []
        unique_trial_user_max_choices = {}
        
        #user_max_choices_values = user_data_model.search_data_block(mturkID=self.mturkID, block_trial=None)
        user_max_choices_values = user_data_model.get_data_by_block(mturkID=self.mturkID, block_value=self.block)

        if user_max_choices_values is not None:
            for trial_block, data in user_max_choices_values.items():
                trial = data.get('Trial', None)
                user_max = data.get('UserChoosedMaxChoice', None)

                if trial not in unique_trial_user_max_choices:
                    unique_trial_user_max_choices[trial] = user_max
                    user_max_choices.append(user_max)
                    #print(f"Mturk ID: {mturk_id}, Trial: {trial}, User Max Choices: {user_max_choices}")
        

        return user_max_choices

    def calculateUserMaximizingValues(self,dataMaxValues, half):
        # Split the data into first half and second half
        first_half_data = np.array(dataMaxValues)[:half-1]### exclude value of trial 50 from my list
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
            new_behavior = {
                'Max_Before':userbehavior[0],
                'Max_After':userbehavior[1],
                'Type_Behavior':userbehavior[2],
                'Block':self.block
            }

            user_behavior_data_model.insert_data(mturkID=self.mturkID, block=self.block, data=new_behavior)

            #print("New behavior added successfully!")
        except Exception as e:
            print(f"Error adding new behavior: {str(e)} ->{self.mturkID}")


























    def save_all_data_to_files(self, excluded):
        try:
         
            parent_folder = "Maria-binary-choice-Exp2-Int-AllTime"
            os.makedirs(parent_folder, exist_ok=True)  # Create the GameData parent folder

            if excluded == "excluded":
                parent_folder_condition = os.path.join(parent_folder, "ExcludedParticipants")
            else:
                parent_folder_condition = os.path.join(parent_folder, self.condition)
            
            os.makedirs(parent_folder_condition, exist_ok=True)



            if self.block == 2 and 'All_' not in self.condition:
                parent_folder_blendedValues = os.path.join(parent_folder, "BlendedValues")
                os.makedirs(parent_folder_blendedValues, exist_ok=True)

                file_path = f"{parent_folder_blendedValues}/{self.condition}_BV_{self.userID}.txt"
                # Save the DataFrame to a text file
                self.agent.aggregate_details.to_csv(file_path,  index=False)

                #with open(f"{parent_folder_blendedValues}/{self.condition}_BV_{self.userID}.txt", 'w') as file:
                    # Redirect stdout to the file
                    
                    #pp(self.agent.details)

                # Restore stdout to the console
                #sys.stdout = sys.__stdout__



            data_folders = ["User_Details", "User_Data", "IBL_Data", "User_Behavior", "Dynamic_Threshold", "Fitting_Metric"]

            for folder in data_folders:
                folder_path = os.path.join(parent_folder_condition, folder)
                os.makedirs(folder_path, exist_ok=True)
            
            ## Save all the data for the mturkID participant

            participantID = user_details_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/User_Details/{self.mturkID}_user_details.csv")

            if participantID != '':

                user_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/User_Data/{participantID}_user_data.csv", participant_ID=participantID, condition=self.condition)
                ibl_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/IBL_Data/{participantID}_ibl_data.csv",participant_ID=participantID, condition=self.condition)
                user_behavior_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/User_Behavior/{participantID}_user_behavior_data.csv",participant_ID=participantID, condition=self.condition)
                dynamic_threshold_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/Dynamic_Threshold/{participantID}_threshold_data.csv",participant_ID=participantID, condition=self.condition)
                #fitting_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/Fitting_Metric/{participantID}_fitting_data.csv",participant_ID=participantID, condition=self.condition)

                print(f"\nAll data saved to CSV files for {self.mturkID}")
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