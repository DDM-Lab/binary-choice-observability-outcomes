import os
import numpy as np
from pyibl import Agent
import pandas as pd
from datetime import datetime


NOISE = False
DEFAULT_UTILITY = 30   

script_dir = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(script_dir,"Data")

fitting_data_model = {}
ibl_data_model = {}

class Fitting_IBL:
    #TRIALS = 100  # fixed parameter by the data
    
    def __init__(self, mturkID, userID, totalTrials, condition, nonStationaryPos):
        self.mturkID = mturkID
        self.userID = userID
        self.condition = condition
        self.nonStationaryPos = nonStationaryPos
        self.TRIALS = totalTrials
        

    def initializeAgent(self, decay, hasTracing, phase):
        
        self.hasTracing = hasTracing
        
        self.decay = decay

        self.phase = phase

        self.outcome_risky_high = 10 if '_DCI' in self.condition else 1000
        self.trial = -1
        
        self.agent = Agent(f"BT_AB", default_utility=DEFAULT_UTILITY,decay=self.decay, noise=NOISE, default_utility_populates=True)
        

        self.agent.details = True
        self.agent.reset()
        
        
        if "_DCI" in self.condition:
            self.agent.populate('A', 125)
            self.agent.populate('B', 125)
        else:## Decreasing Condition DCD
            self.agent.populate('A', 625)
            self.agent.populate('B', 625)
            
        

        #self.experiencedEV_A = {}
        #self.experiencedEV_B = {}
        self.experienceOptions = True
        self.lastChoice_Model = "-"
        self.lastChoice_User =  "-"
        self.choice = None

        self.data_objects = []
    
    def runModel(self, userChoice, userOutcomeStat, userOutcomeNonStat):

        # Create a list to store the data objects
        #self.data_objects = []

        if self.trial <= self.TRIALS:
            if self.trial == -1:
                experiencedChoicesInc = ['A', 'B']
                experiencedChoicesDec = ['B', 'A']

                for i in range(2):

                    if self.nonStationaryPos == "Right":
                        self.choice = self.agent.choose(['A', 'B'])
                        if "_DCI" in self.condition:
                            self.agent.respond(0, experiencedChoicesInc[i])
                        else:
                            self.agent.respond(0, experiencedChoicesDec[i])

                    else:  # B is in the left side
                        self.choice = self.agent.choose(['B', 'A'])
                        if "_DCI" in self.condition:
                            self.agent.respond(0, experiencedChoicesInc[i])
                        else:
                            self.agent.respond(0, experiencedChoicesDec[i])
                    
                    self.trial += 1
            
            if userChoice == 'A':
                outcome = userOutcomeStat
                #self.experiencedEV_A[self.trial] = userOutcomeStat
            else:
                outcome = userOutcomeNonStat
                #self.experiencedEV_B[self.trial] = userOutcomeNonStat   


            
            # to mimic the behavior of the buttons with the options
                # sometimes risky being on the rigth button sometimes risky being on the left
                # A is Risky Stationary and B is Risky Non-Stationary
            if self.nonStationaryPos == "Right":
                self.choice, d_choice = self.agent.choose(['A', 'B'], True)
            else:  # B is in the left side
                self.choice, d_choice = self.agent.choose(['B', 'A'], True)

            for details in d_choice:
                op = details['choice']
                if op == 'A':
                    bl_A = round(details['blended_value'], 3)
                else:
                    bl_B = round(details['blended_value'], 3)

            ## AltRate Only exists after trial 1
            if self.trial > 1:
                model_AltRate = 1 if self.lastChoice_Model != self.choice else 0
                user_AltRate = 1 if self.lastChoice_User != userChoice else 0
            else:
                model_AltRate = None
                user_AltRate = None


            if  self.hasTracing:
                #### BEGIN When doing tracing

                if self.choice != userChoice:
                    modelWasSyncUser = 0
                    self.agent.respond(outcome, userChoice)
                else:
                    modelWasSyncUser = 1
                    self.agent.respond(outcome)

                #### END When doing tracing
            else:
                ## BEGIN when running without tracing

                if self.choice != userChoice:
                    modelWasSyncUser = 0  
                else:
                    modelWasSyncUser = 1
                
                self.agent.respond(userOutcomeStat if self.choice == 'A' else userOutcomeNonStat)

                ## END when running without tracing






            # Check Expected Value for each option and see if participant choosed the one with higer value or not
            ev_Static = (500*0.5) + (0*0.5)
            ev_NonStatic = (self.outcome_risky_high*0.5) + (0*0.5)

            if ev_Static == ev_NonStatic:  # Safe and Risky had the higher expected value
                model_max_rate = 1
                user_max_rate = 1
            elif ev_Static > ev_NonStatic: # Safe was the higher expected value
                user_max_rate = 1 if userChoice == 'A' else 0
                model_max_rate = 1 if self.choice == 'A' else 0
            elif ev_NonStatic > ev_Static:  # Risky was the higher expected value
                user_max_rate = 1 if userChoice == 'B' else 0
                model_max_rate = 1 if self.choice == 'B' else 0

            
            if '_DCD' in self.condition:
                self.outcome_risky_high -= 10
            elif '_DCI' in self.condition:
                self.outcome_risky_high += 10


            self.saveIBLdata(userOutcomeStat, userOutcomeNonStat,
                                self.choice, userChoice, modelWasSyncUser, model_max_rate, 
                                model_AltRate, ev_Static, ev_NonStatic, bl_A, bl_B)
            

            self.trial += 1

            self.lastChoice_Model = self.choice
            self.lastChoice_User = userChoice

            #print(f'model {self.trial-1} = ')
            #print([userChoice, 1 if userChoice == 'A' else 0 , self.choice, 1 if self.choice == 'A' else 0, user_AltRate, user_max_rate, model_AltRate, model_max_rate, modelWasSyncUser])
                
            return [userChoice, 1 if userChoice == 'A' else 0 , self.choice, 1 if self.choice == 'A' else 0, user_AltRate, user_max_rate, model_AltRate, model_max_rate, modelWasSyncUser]
        
        else:
            return "FAILED"
    


    def saveIBLdata(self, StatOutcome, NonStatOutcome, 
                    ModelChoice, UserChoice, ModelWasSyncUser, ModelChoosedMaxChoice,ModeAltRate,
                    EV_Stat, EV_NonStat, BL_A, BL_B):
        try:
            new_element = {
                'StatOutcome':StatOutcome,
                'NonStatOutcome':NonStatOutcome,
                'Phase':self.phase,
                'Trial':self.trial,

                'AgentTime':self.agent.time,

                'ModelChoice':ModelChoice,
                'UserChoice':UserChoice,
                'ModelWasSyncUser':ModelWasSyncUser,
                'ModelChoosedMaxChoice':ModelChoosedMaxChoice,

                'ModelAltRate':ModeAltRate,

                'EV_Stat':EV_Stat,
                'EV_NonStat':EV_NonStat, 
                'BL_A':BL_A,
                'BL_B':BL_B,
                'Decay_Value':self.agent.decay
            }

            ibl_data_model.insert_data(mturkID=self.mturkID, block_trial=f'{self.phase}_{self.trial}', decay_value=self.agent.decay, data=new_element)
            
            
            #print('IBL Data inserted successfully!')
        except Exception as e:
            print(f'IBL Data Error: {str(e)} ->{self.mturkID}')




    def runFiting(self, data, hasTracing, personalizedModel):
        #trials = 100

        #for p in range(0,len(data)):
        # Initialize a dictionary to store participant data
        decay_data = []

        if personalized_model:

            start = 0.10
            end = 3.00
            step = 0.01
            d_values = [round(start + i * step, 2) for i in range(int((end - start) / step) + 1)]
        else:
            d_values = [0.5]

        try:
            for d_value in d_values:
                # p is the data for each participant
                
                # Initialize a dictionary for each decay value
                
                for p in range(0,len(data)):
                    trial = int(data[p][0])
                    
                    if trial == 1:## start a new trial for a new participant
                    
                        #gc.collect()

                        participantData = [[] for _ in range(self.TRIALS)]
                    
                        self.initializeAgent(decay=d_value, hasTracing=hasTracing, phase=data[p][4])

                    userChoice = data[p][1]
                    userOutcomeStat = data[p][2]
                    userOutcomeNonStat = data[p][3]

                    

                    trialRes = self.runModel(userChoice, userOutcomeStat, userOutcomeNonStat)
                    #print(trialRes)


                    # Calculate the difference between modelchoice and userchoice
                    diff = trialRes[1] - trialRes[3]

                    ## range starts in 0
                    participantData [trial-1] = [self.mturkID, d_value, trial, trialRes[0], trialRes[1], trialRes[2], trialRes[3], trialRes[4],trialRes[5],trialRes[6], trialRes[7],trialRes[8], diff]


                    if trial == self.TRIALS:
                        decay_data.append(participantData)
        except Exception as e:
            print(f"Error retrieving runFiting: {e} ->{self.mturkID}")
        
        best_decay_value = self.calculateFittingMetric(decay_data, hasTracing, personalizedModel)
        return best_decay_value

    def calculateFittingMetric(self, decay_data, hastracing, personalizedModel):

        max_syncRate = -1 ## starts with a negative value that will never be experienced
        best_decay_value = None

        try:
            for data in decay_data:
                # Extract decay value
                
                decay_value = data[0][1]  # Assuming decay is constant for each file
                
                # Extract the relevant columns: user_max_rate = 8 and model_max_rate = 10
                #user_ACC = self.CalculateACC([row[8] for row in data])
                #model_ACC = self.CalculateACC([row[10] for row in data])

                #model_user_SyncRate  = [row[11] for row in data]
                #SyncRate = sum(model_user_SyncRate) / len(model_user_SyncRate)

                # Select trials for each measurement
                maxrate_data = data[0:49] + data[51:100]
                syncrate_data = data[1:49] + data[51:100]

                if len(data) != 100:
                    print(f"WARNING: Expected 100 trials, got {len(data)} -> {self.mturkID}")
                    continue

                assert len(maxrate_data) == 98
                assert len(syncrate_data) == 97

                # -----------------------------
                # SYNC RATE (Trials 2-49, 52-100)
                # -----------------------------
                model_user_SyncRate = [row[11] for row in syncrate_data]
                SyncRate = sum(model_user_SyncRate) / len(model_user_SyncRate)

                
                ## HUMAN MAX_RATE Calculations

                H_model_user_MaxRate  = [row[8] for row in maxrate_data]
                H_MaxRate_All = sum(H_model_user_MaxRate) / len(H_model_user_MaxRate)
                
                # Block 1: Trials 1-49
                H_model_user_MaxRate  = [row[8] for row in data[0:49]]
                H_MaxRate_B1 = sum(H_model_user_MaxRate) / len(H_model_user_MaxRate)

                # Block 2: Trials 52-100
                H_model_user_MaxRate  = [row[8] for row in data[51:100]]
                H_MaxRate_B2 = sum(H_model_user_MaxRate) / len(H_model_user_MaxRate)

                # Last 30 trials: Trials 71-100
                H_model_user_MaxRate  = [row[8] for row in data[70:100]]
                H_MaxRate_Last30 = sum(H_model_user_MaxRate) / len(H_model_user_MaxRate)





                ## MODEL MAX_RATE Calculations
                
                # Overall: Trials 1-49, 52-100
                M_model_user_MaxRate  = [row[10] for row in maxrate_data]
                M_MaxRate_All = sum(M_model_user_MaxRate) / len(M_model_user_MaxRate)

                # Block 1: Trials 1-49
                M_model_user_MaxRate  = [row[10] for row in data[0:49]]
                M_MaxRate_B1 = sum(M_model_user_MaxRate) / len(M_model_user_MaxRate)

                # Block 2: Trials 52-100
                M_model_user_MaxRate  = [row[10] for row in data[51:100]]
                M_MaxRate_B2 = sum(M_model_user_MaxRate) / len(M_model_user_MaxRate)

                # Last 30 trials: Trials 71-100
                M_model_user_MaxRate  = [row[10] for row in data[70:100]]
                M_MaxRate_Last30 = sum(M_model_user_MaxRate) / len(M_model_user_MaxRate)


                
                
                # Calculate MSE for each decay
                #mse = self.mean_squared_error(user_ACC, model_ACC)
                #rmse = math.sqrt(mse)
                
                new_MaxSyncRate_data = {
                    'decay_value':decay_value,
                    'SyncRate': SyncRate,

                    'H_MaxRate_All': H_MaxRate_All,
                    'H_MaxRate_B1': H_MaxRate_B1,
                    'H_MaxRate_B2': H_MaxRate_B2,
                    'H_MaxRate_Last30': H_MaxRate_Last30,

                    'M_MaxRate_All': M_MaxRate_All,
                    'M_MaxRate_B1': M_MaxRate_B1,
                    'M_MaxRate_B2': M_MaxRate_B2,
                    'M_MaxRate_Last30': M_MaxRate_Last30,

                    'tracing': hastracing
                    ##'MSE':mse, 
                    ##'RMSE':rmse,
                    ##'ACC_User': user_ACC,
                    ##'ACC_Model': model_ACC
                }

                fitting_data_model.insert_data(mturkID=self.mturkID, decay_value=decay_value, data=new_MaxSyncRate_data)
                
                
                # Update maximum SyncRate and corresponding decay value
                if SyncRate >= max_syncRate:
                    max_syncRate = SyncRate
                    best_decay_value = decay_value
        except Exception as e:
            print(f"Error retrieving calculateRMSE: {e} ->{self.mturkID}")
        
        parent_folder = "Exp2_Fitting"
        os.makedirs(parent_folder, exist_ok=True)  
        parent_folder_condition = os.path.join(parent_folder, self.condition, f'Tracing_{hastracing}')
        os.makedirs(parent_folder_condition, exist_ok=True)

        data_folders = ["IBL_Data", f'Fitting_Metric']

        #for folder in data_folders:
        #    folder_path = os.path.join(parent_folder_condition, folder)
        #    os.makedirs(folder_path, exist_ok=True)
        
        # if hastracing:
        #fitting_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/Fitting_Metric/fitting_data_{self.condition}.csv",participant_ID=self.userID, condition=self.condition)
        #ibl_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/IBL_Data/ibl_data_{self.condition}.csv",participant_ID=self.userID, condition=self.condition)
        

        folder_path = os.path.join(parent_folder, "Phase1")
        os.makedirs(folder_path, exist_ok=True)

        if personalizedModel:
        
            fitting_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder}/Phase1/fitting_data_P1_S2.csv",
                                            participant_ID=self.userID, condition=self.condition)
            ibl_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder}/Phase1/all_IBLData_P1_S2.csv",
                                        participant_ID=self.userID, condition=self.condition)


            ibl_data_model.save_Data_CSV_Decay(mturkID=self.mturkID, csv_filename=f"{parent_folder}/Phase1/all_IBLData_BestDecay_P1_S2.csv", 
                                            participant_ID=self.userID, condition=self.condition, decay_value=best_decay_value)
        else:
            ibl_data_model.save_Data_CSV_Decay(mturkID=self.mturkID, csv_filename=f"{parent_folder}/Phase1/all_IBLData_Fixed_P1_S2.csv", 
                                                        participant_ID=self.userID, condition=self.condition, decay_value=0.5)
        # else:
        #     fitting_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/fitting_data_NoTracing_{self.condition}.csv",participant_ID=self.userID, condition=self.condition)

        return best_decay_value
    






class IBLdata_Model:
    def __init__(self):
        self.ibl_data = {}

    def insert_data(self, mturkID, block_trial, decay_value, data):
        if mturkID not in self.ibl_data:
            self.ibl_data[mturkID] = {}

        if decay_value not in self.ibl_data[mturkID]:
            self.ibl_data[mturkID][decay_value] = {}

        # Adding a new item to the dictionary
        #data['date_time'] = datetime.now().strftime("%m/%d/%Y %H:%M:%S")
        data['date'] = datetime.now().strftime("%m/%d/%Y")
        data['time'] = datetime.now().strftime("%H:%M:%S.%f")

        self.ibl_data[mturkID][decay_value][block_trial] = data

    def update_data(self, mturkID, block_trial, new_data, decay_value):
        if mturkID in self.ibl_data:
            self.ibl_data[mturkID][decay_value][block_trial].update(new_data)
            

    def search_data_block(self, mturkID, block_trial, decay_value):
        if block_trial != None:
            return self.ibl_data[mturkID][decay_value].get(block_trial, None)
        else:
            #return self.ibl_data.get(mturkID, None)
            return self.ibl_data[mturkID].get(decay_value, None)
	
    def search_data_StartEnd(self, mturkID, block_trial_start, block_trial_end, decay_value):
        # Retrieve data within the specified block_trial interval
        if mturkID in self.ibl_data:
            # Check whether the requested decay exists
            if decay_value not in self.ibl_data[mturkID]:
                return None
        
            data_within_interval = {
                block_trial: data 
                for block_trial, data in self.ibl_data[mturkID][decay_value].items()
                if self.is_within_range(block_trial_start, block_trial, block_trial_end)
            }
            return data_within_interval	
        else:
            return None
        
    def is_within_range(self, block_trial_start, block_trial, block_trial_end):

        split_values = block_trial.split('_')
        block_data = int(split_values[0])
        trial_data = int(split_values[1])

        split_values = block_trial_start.split('_')
        block_start = int(split_values[0])
        trial_start = int(split_values[1])

        split_values = block_trial_end.split('_')
        block_end = int(split_values[0])
        trial_end = int(split_values[1])

        # Check if block_data is equal to block_start and block_end
        block_check = block_data == block_start == block_end
        # Check if trial_data is within the trial_start and trial_end range
        trial_check = trial_start <= trial_data <= trial_end

        # Check if Block and Trial are within the specified range
        return block_check and trial_check

    def save_Data_CSV(self, mturkID, csv_filename, participant_ID, condition):
        if mturkID in self.ibl_data:
            try:
                user_records = self.ibl_data[mturkID]
                #df = pd.DataFrame.from_dict(user_records, orient='index')

                all_records = []

                for decay, trials in user_records.items():
                    for block_trial, data in trials.items():
                        record = data.copy()
                        record['Decay_Value'] = decay
                        all_records.append(record)

                df = pd.DataFrame(all_records)

                #print(df)
                
                # Add participanID and , condition columns to the DataFrame
                df['participantID'] = participant_ID
                df['Condition'] = condition
                
                # Write DataFrame to CSV
                # Check if the file exists
                if os.path.isfile(csv_filename):
                    # Append data to existing file without writing the header
                    df.to_csv(csv_filename, index=False, mode='a', header=False)
                else:
                    # Write data to new file with header
                    df.to_csv(csv_filename, index=False)

                return True
            except Exception as e:
                print(f"An error occurred saving IBLdata_Model to CSV: {e} ->{mturkID}")
                return False
        else:
            return False  # User does not exist

    def save_Data_CSV_Decay(self, mturkID, csv_filename, participant_ID, condition, decay_value):
        if mturkID in self.ibl_data:
            try:
                user_records = self.ibl_data[mturkID][decay_value]
                df = pd.DataFrame.from_dict(user_records, orient='index')

                # Add participantID and condition columns
                df['participantID'] = participant_ID
                df['Condition'] = condition

                # Write filtered DataFrame to CSV
                # Check if the file exists
                if os.path.isfile(csv_filename):
                    # Append data to existing file without writing the header
                    df.to_csv(csv_filename, index=False, mode='a', header=False)
                else:
                    # Write data to new file with header
                    df.to_csv(csv_filename, index=False)                

                return True

            except Exception as e:
                print(f"An error occurred saving IBLdata_Model to CSV: {e} -> {mturkID}")
                return False
        else:
            return False
    

    def delete_participant_data(self, mturkID):
        if mturkID in self.ibl_data:
            self.ibl_data.pop(mturkID)
            return True
        else:
            return False  # Participant data does not exist









class FittingMetric_Model:
    def __init__(self):
        self.fittingMetric_data = {}

    def insert_data(self, mturkID, decay_value, data):
        if mturkID not in self.fittingMetric_data:
            self.fittingMetric_data[mturkID] = {}
        
        # Adding a new item to the dictionary
        #data['date_time'] = datetime.now().strftime("%m/%d/%Y %H:%M:%S")
        data['date'] = datetime.now().strftime("%m/%d/%Y")
        data['time'] = datetime.now().strftime("%H:%M:%S.%f")

        self.fittingMetric_data[mturkID][decay_value] = data

    #def update_data(self, mturkID, new_data):
    #    if mturkID in self.rmse_data:
    #        self.rmse_data[mturkID].update(new_data)
    #        return True
    #    else:
    #        return False  # User does not exist

    def search_data(self, mturkID):
        return self.fittingMetric_data.get(mturkID, None)
		

    def save_Data_CSV(self, mturkID, csv_filename, participant_ID, condition):
        if mturkID in self.fittingMetric_data:
            try:
                user_records = self.fittingMetric_data[mturkID]

                
                df = pd.DataFrame.from_dict(user_records, orient='index')
                #print(df)
                
                # Add participantID and , condition columns to the DataFrame
                df['participantID'] = participant_ID
                df['Condition'] = condition
                
                # Write DataFrame to CSV
                # Check if the file exists
                if os.path.isfile(csv_filename):
                    # Append data to existing file without writing the header
                    df.to_csv(csv_filename, index=False, mode='a', header=False)
                else:
                    # Write data to new file with header
                    df.to_csv(csv_filename, index=False)
                return True
            except Exception as e:
                print(f"An error occurred saving RMSE_Model to CSV: {e} ->{mturkID}")
                return False
        else:
            return False  # User does not exist
    

    def delete_participant_data(self, mturkID):
        if mturkID in self.fittingMetric_data:
            self.fittingMetric_data.pop(mturkID)
            return True
        else:
            return False  # Participant data does not exist
        

if __name__ == "__main__":

    fitting_data_model = FittingMetric_Model()
    ibl_data_model = IBLdata_Model()

    userDecisions = "all_UserData_S2.csv"
    all_data = pd.read_csv(os.path.join(DATA_FILE, userDecisions))

    userDetails = "all_UserDetails_S2.csv"
    userDetails_data = pd.read_csv(os.path.join(DATA_FILE, userDetails))

    

    # Filter data to include only Phase 1
    all_data = all_data[all_data["Phase"] == 1].copy()

    """ # Filter data to include conditions containing "IBLP"
    all_data = all_data[all_data["Condition"].str.contains("IBLTP_", na=False)].copy()
    userDetails_data = userDetails_data[userDetails_data["Condition"].str.contains("IBLTP_", na=False)].copy()
    personalized_model = True """



    # Filter data to include conditions containing "IBLP"
    all_data = all_data[all_data["Condition"].str.contains("IBLTD_", na=False)].copy()
    userDetails_data = userDetails_data[userDetails_data["Condition"].str.contains("IBLTD_", na=False)].copy()
    personalized_model = False




    listParticipants = all_data['participantID'].unique()
    print("Number of unique participants (UserData):", len(listParticipants))

    listParticipants_Details = userDetails_data['participantID'].unique()
    print("Number of unique participants (UserDetails):", len(listParticipants_Details))


    """ # Get unique participant IDs as sets
    participants_UserData = set(all_data['participantID'].unique())
    participants_Details = set(userDetails_data['participantID'].unique())

    # Participants in UserData but not in UserDetails
    missing_in_Details = participants_UserData - participants_Details

    # Participants in UserDetails but not in UserData
    missing_in_UserData = participants_Details - participants_UserData

    print("Participants in UserData but not UserDetails:", len(missing_in_Details))
    print(missing_in_Details)

    print("Participants in UserDetails but not UserData:", len(missing_in_UserData))
    print(missing_in_UserData)

    # Check whether both datasets contain exactly the same participants
    print("Same participants in both datasets:", participants_UserData == participants_Details) """
    

    for participant in listParticipants:

        participantData = all_data[all_data['participantID'] == participant]
        participantData["Trial"] = pd.to_numeric(participantData["Trial"], errors="coerce")

        ## order the data by "participantID", "Trial"
        column_order = ["participantID", "Trial"]
        # Sort the DataFrame based on the specified columns
        participantData = participantData.sort_values(by=column_order)

        participantDecisions = participantData[['Trial','UserChoice', 'StatOutcome', 'NonStatOutcome', 'Phase']].values


        general_details = userDetails_data.loc[userDetails_data['participantID'] == participant]

        mturk = general_details.iloc[0]['MturkID']

        user_condition = general_details.iloc[0]['Condition']
        user_NonStatPos = general_details.iloc[0]['NonStationaryPosition']

        tracing = True

        fit = Fitting_IBL(mturkID=mturk, userID=participant,totalTrials=100,condition=user_condition, nonStationaryPos=user_NonStatPos)
        fit.runFiting(participantDecisions, tracing, personalized_model)

        print(participant, " - ", user_condition)

        ## Delete all the data for the mturkID participant
        fitting_data_model.delete_participant_data(mturk)
        ibl_data_model.delete_participant_data(mturk)