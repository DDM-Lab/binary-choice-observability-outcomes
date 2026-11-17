import os
import numpy as np
import pandas as pd
from datetime import datetime

import math

  

script_dir = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(script_dir,"Data")

# WSLS strategy parameters (default 1.0 = strict deterministic WSLS)
p_stay_win = 1.0
p_shift_loss = 1.0

class WSLSModel:
    def __init__(self):
        self.model_data = {}

    def insert_data(self, mturkID, trial, data):
        if mturkID not in self.model_data:
            self.model_data[mturkID] = {}
        
        # Adding a new item to the dictionary
        #data['date_time'] = datetime.now().strftime("%m/%d/%Y %H:%M:%S")
        data['date'] = datetime.now().strftime("%m/%d/%Y")
        data['time'] = datetime.now().strftime("%H:%M:%S.%f")

        self.model_data[mturkID][trial] = data


    def search_data(self, mturkID):
        return self.model_data.get(mturkID, None)
		

    def save_Data_CSV(self, mturkID, csv_filename, participant_ID, condition):
        if mturkID in self.model_data:
            try:
                user_records = self.model_data[mturkID]

                
                df = pd.DataFrame.from_dict(user_records, orient='index')
                #print(df)
                
                # Add participantID and , condition columns to the DataFrame
                df['participantID'] = participant_ID
                df['condition'] = condition
                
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
                print(f"An error occurred saving WinStayLoseSift_Model to CSV: {e} ->{mturkID}")
                return False
        else:
            return False  # User does not exist
    

    def delete_participant_data(self, mturkID):
        if mturkID in self.model_data:
            self.model_data.pop(mturkID)
            return True
        else:
            return False  # Participant data does not exist
        

class WinStayLoseShift:
        
    def __init__(self, mturkID, userID, totalTrials, condition, p_stay_win=1.0, p_shift_loss=1.0):
        self.mturkID = mturkID
        self.userID = userID
        self.condition = condition
        #self.nonStationaryPos = nonStationaryPos
        self.TRIALS = totalTrials
        
        self.lastChoice_Model = "-"
        self.lastChoice_User = "-"
        self.lastReward_User = None
        
        self.choice_Model = None
        self.prob_A = None

        self.outcome_risky_high = 10 if '_DCI' in self.condition else 1000
        

    def WSLS_model (self, user_data):

        for p in range(0,len(user_data)):
            trial = int(user_data[p][0])
                            
            if trial == 1:## start a new trial for a new participant
                            
                #gc.collect()
        
                participantData = [[] for _ in range(self.TRIALS)]
                                    
            userChoice = user_data[p][1]
            userOutcomeStat = user_data[p][2]
            userOutcomeNonStat = user_data[p][3]



            # ==========================================================
            # STEP 1: CHOICE PREDICTION (WSLS Decision Rule)
            # Uses the previous trial's choice and reward BEFORE seeing this trial's outcome
            # ==========================================================

            prob_stay = None
            prob_shift = None

            # If Trial 1 (no previous outcome exists), assumes a 50/50 baseline prediction.
            # Otherwise, applies the WSLS heuristic based on the human's previous trial:
            #   - Win (prev_reward > 0): Stay with prev_choice with probability p_stay_win
            #   - Lose (prev_reward == 0): Shift away from prev_choice with probability p_shift_loss

            if trial == 1 or self.lastChoice_User == "-":
                self.prob_A = 0.5
                self.choice_Model = np.random.choice(["A", "B"])
            else:
                if self.lastReward_User > 0:
                    # WIN-STAY: Repeat previous choice
                    prob_stay = p_stay_win
                    self.prob_A = prob_stay if self.lastChoice_User == "A" else (1.0 - prob_stay)
                else:
                    # LOSE-SHIFT: Switch to the opposite option
                    prob_shift = p_shift_loss
                    self.prob_A = (1.0 - prob_shift) if self.lastChoice_User == "A" else prob_shift

                # Deterministic model prediction (for strict WSLS, p_stay_win = 1.0 and p_shift_loss = 1.0)
                self.choice_Model = "A" if self.prob_A >= 0.5 else "B"
            

            if self.choice_Model != userChoice:
                modelWasSyncUser = 0
            else:
                modelWasSyncUser = 1

            # Determine the actual reward the human received on this trial
            reward = userOutcomeStat if userChoice == "A" else userOutcomeNonStat


            # ==========================================================
            # STEP 2: OUTCOME EVALUATION (Win vs. Loss Classification)
            # Classifies the current reward to prepare the state for the next trial
            # ==========================================================

            # Win condition: reward > 0 (triggers "Stay" on t+1)
            # Lose condition: reward == 0 (triggers "Shift" on t+1)
            is_win = 1 if reward > 0 else 0
            expected_next_action = "Stay" if is_win == 1 else "Shift"


            # ==========================================================
            # STEP 3: STATE UPDATE (Memoryless State Replacement)
            # Unlike other models this model simply overwrites memory with the current trial's choice and reward.
            # ==========================================================

            self.lastChoice_Model = self.choice_Model
            self.lastChoice_User = userChoice
            self.lastReward_User = reward


            # ==========================================================
            # STEP 4: SAVE TRIAL DATA
            # Record the prediction alongside the actual human action and WSLS state
            # ==========================================================

            # Check Expected Value for each option and see if participant choosed the one with higer value or not
            ev_Static = (500*0.5) + (0*0.5)
            ev_NonStatic = (self.outcome_risky_high*0.5) + (0*0.5)
            
            if ev_Static == ev_NonStatic:  # Safe and Risky had the higher expected value
                model_max_rate = 1
                user_max_rate = 1
            elif ev_Static > ev_NonStatic: # Safe was the higher expected value
                user_max_rate = 1 if userChoice == 'A' else 0
                model_max_rate = 1 if self.choice_Model == 'A' else 0
            elif ev_NonStatic > ev_Static:  # Risky was the higher expected value
                user_max_rate = 1 if userChoice == 'B' else 0
                model_max_rate = 1 if self.choice_Model == 'B' else 0
            
                        
            if '_DCD' in self.condition:
                self.outcome_risky_high -= 10
            elif '_DCI' in self.condition:
                self.outcome_risky_high += 10


            participantData = {
                'MturkID': self.mturkID,
                'Trial': trial,
                'Prob_A': round(self.prob_A, 3),
                'User_Choice': userChoice,
                'User_Choice_Coded': 1 if userChoice == 'A' else 0,
                'User_Max_Rate': user_max_rate,
                'Prob_Stay': round(prob_stay, 3) if prob_stay is not None else '-',
                'Prob_Shift': round(prob_shift, 3) if prob_shift is not None else '-',
                'Model_Choice': self.choice_Model,
                'Model_Choice_Coded': 1 if self.choice_Model == 'A' else 0,
                'Model_Max_Rate': model_max_rate,
                'Model_Was_Sync_User': modelWasSyncUser,
                'Reward_User_Received': reward,
                'Is_Win': is_win,
                'Expected_Next_Action': expected_next_action
            }

            WSLS_data_model.insert_data(mturkID=self.mturkID, trial=trial, data=participantData)

            if trial == self.TRIALS:
                parent_folder = "Exp1_ExtraModels_Results"
                os.makedirs(parent_folder, exist_ok=True)  # Create the parent folder
                            
                #parent_folder_condition = os.path.join(parent_folder, self.condition)       
                #os.makedirs(parent_folder_condition, exist_ok=True)
            
                WSLS_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder}/WinStayLoseShift_data_S1.csv",participant_ID=self.userID, condition=self.condition)
                #WSLS_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/WinStayLoseShift_Inc.csv",participant_ID=self.userID, condition=self.condition)
                #WSLS_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/WinStayLoseShift_Dec.csv",participant_ID=self.userID, condition=self.condition)
            

if __name__ == "__main__":

    WSLS_data_model = WSLSModel()

    userDecisions_list = [
        "NUP_DCI_NPD_NIC_FP_User_Data.csv",
        "NUP_DCD_NPD_NIC_FP_User_Data.csv",
        "UPIBL_DCI_NPD_IC_FP_User_Data.csv",
        "UPIBL_DCD_NPD_IC_FP_User_Data.csv",
    ]

    userDetails_list = [
        "NUP_DCI_NPD_NIC_FP_User_Details.csv",
        "NUP_DCD_NPD_NIC_FP_User_Details.csv",
        "UPIBL_DCI_NPD_IC_FP_User_Details.csv",
        "UPIBL_DCD_NPD_IC_FP_User_Details.csv",
    ]


    for decisions_file, details_file in zip(userDecisions_list, userDetails_list):
        print(f"Processing: {decisions_file} + {details_file}")

        all_data = pd.read_csv(os.path.join(DATA_FILE, decisions_file))
        userDetails_data = pd.read_csv(os.path.join(DATA_FILE, details_file))

        listParticipants = all_data['participantID'].unique()

        for participant in listParticipants:
            participantData = all_data[all_data['participantID'] == participant]
            participantData["trial"] = pd.to_numeric(participantData["trial"], errors="coerce")

            ## order the data by "participantID", "trial"
            column_order = ["participantID", "trial"]
            # Sort the DataFrame based on the specified columns
            participantData = participantData.sort_values(by=column_order)

            participantDecisions = participantData[['trial','userChoice', 'statOutcome', 'nonStatOutcome']].values

            general_details = userDetails_data.loc[userDetails_data['participantID'] == participant]

            mturk = general_details.iloc[0]['mturkID']

            user_condition = general_details.iloc[0]['condition']
            #user_NonStatPos = general_details.iloc[0]['nonStationaryPosition']


            model_K = WinStayLoseShift(mturkID=mturk, userID=participant,totalTrials=100,condition=user_condition)
            model_K.WSLS_model(participantDecisions)

            ## Delete all the data for the mturkID participant
            WSLS_data_model.delete_participant_data(mturk)


            