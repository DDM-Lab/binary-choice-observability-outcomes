import os
import numpy as np
import pandas as pd
from datetime import datetime

import math

  

script_dir = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(script_dir,"Data")

#kalman_data_model = {}



init_mean=250.0

### Initial Expected Value (init_mean = 250): Both Option A and Option B are initialized at 
# 250, which represents the overall grand mean of the reward schedule across all 100 trials. 
# Because Option B's non-zero payout drifts linearly across the task (ranging between 10 and 
# 1,000, corresponding to an expected value between 5 and 500), the participant does not 
# know its starting value on Trial 1. Initializing both options at the midpoint (250) 
# provides an unbiased, uninformed prior that allows the filter to rapidly adapt upward or 
# downward as early outcomes are observed.



### Parameter Selection: Because rewards occur on a 0-to-1,000 scale with a 
# 50% chance of yielding zero, variance parameters are expressed in squared reward units. 

obs_var=40000.0     #  sigma_obs^2

# The observation noise (obs_var = 40,000, SD = 200) is set high to reflect the wide 
# trial-to-trial payout swings, preventing the model from overreacting to single zero outcomes. 

proc_var=1000.0     # uncertainty drift (sigma_process^2) 

# The process noise (proc_var = 1,000, SD ≈ 31.6) adds a small amount of uncertainty on each 
# trial so the model never stops learning. Together, this 40-to-1 ratio produces a balanced 
# steady-state learning rate of roughly 15% per trial, allowing the model to smooth out 
# random zeros while still adapting to genuine shifts in reward value.

beta=0.01

### Choice Sensitivity (beta = 0.01): The inverse temperature parameter scales the difference 
# in expected value between Option A and Option B into a choice probability. 
# Because rewards span 0 to 1,000, a beta of 0.01 translates a 100-point advantage into 
# roughly a 73% probability of choosing the higher-valued option. This captures realistic 
# human decision-making, where choices strongly favor the better option while still allowing 
# occasional exploratory switches.

init_var=10000.0

### Initial Uncertainty (init_var = 10,000, SD = 100): This sets the agent's starting doubt 
# before any rewards are observed. Setting init_var higher than the steady-state variance 
# allows the model to learn faster during the first few trials—giving early outcomes more 
# weight—before settling into a stable ~15% learning rate as experience accumulates.


class KalmanFilterModel:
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
                print(f"An error occurred saving KalmanFilter_Model to CSV: {e} ->{mturkID}")
                return False
        else:
            return False  # User does not exist
    

    def delete_participant_data(self, mturkID):
        if mturkID in self.model_data:
            self.model_data.pop(mturkID)
            return True
        else:
            return False  # Participant data does not exist
        



class KalmanFilter:
        
    def __init__(self, mturkID, userID, totalTrials, condition):
        self.mturkID = mturkID
        self.userID = userID
        self.condition = condition
        #self.nonStationaryPos = nonStationaryPos
        self.TRIALS = totalTrials
        self.lastChoice_Model = "-"
        self.lastChoice_User =  "-"
        self.choice_Model = None

        self.means = {"A": init_mean, "B": init_mean}
        self.variances = {"A": init_var, "B": init_var}
        self.prob_A = None

        self.outcome_risky_high = 10 if '_DCI' in self.condition else 1000



    def Kalman_Filter_model (self, user_data):

        for p in range(0,len(user_data)):
            trial = int(user_data[p][0])
                            
            if trial == 1:## start a new trial for a new participant
                            
                #gc.collect()
        
                participantData = [[] for _ in range(self.TRIALS)]
                                    
            userChoice = user_data[p][1]
            userOutcomeStat = user_data[p][2]
            userOutcomeNonStat = user_data[p][3]



            # ==========================================================
            # STEP 1: CHOICE PREDICTION (Decision Rule)
            # Uses current beliefs BEFORE seeing this trial's reward
            # ==========================================================

            # (P(ChooseA})= 1/ (1 + exp(-β (mA - mB))
            # If (mA > mB), the model predicts A as the most likely answer.
            # The parameter β (inverse temperature) controls how deterministic the choices are. High β means the subject almost always picks the higher-valued option; low β means choices are noisier.

            
            diff = np.clip(beta * (self.means["A"] - self.means["B"]), -500, 500)
            self.prob_A = 1.0 / (1.0 + np.exp(-diff))

            if trial == 1:
                ## The probabiltiy is 0.5 since both options have the same expected value.
                ##  We use a similar aproach as the one in the WSLS model and first choice is random
                self.choice_Model = np.random.choice(["A", "B"])
            else:
                self.choice_Model = "A" if self.prob_A >= 0.5 else "B"


            if self.choice_Model != userChoice:
                modelWasSyncUser = 0
            else:
                modelWasSyncUser = 1

            reward = userOutcomeStat if userChoice == 'A' else userOutcomeNonStat

            


            # ==========================================================
            # STEP 2: TIME UPDATE (Kalman Prediction Step)
            # Uncertainty grows slightly for BOTH options on every trial
            # ==========================================================



            self.variances["A"] += proc_var
            self.variances["B"] += proc_var



            # ==========================================================
            # STEP 3: MEASUREMENT UPDATE (Kalman Update Step)
            # Only the option the human actually chose gets updated
            # ==========================================================

            # (K_t=(v_chosen + sigma_process^2) / (v_chosen + sigma_process^2 + sigma_obs^2)
            # m_chosen =  m_chosen + K_t(Reward_t - m_chosen)
            # v_chosen = (1-K_t) (v_chosen + sigma_process^2)

            k_gain = self.variances[userChoice] / (self.variances[userChoice] + obs_var)
            self.means[userChoice] += k_gain * (reward - self.means[userChoice])
            self.variances[userChoice] *= 1.0 - k_gain


            # ==========================================================
            # STEP 4: SAVE TRIAL DATA
            # Record the prediction alongside the actual human action
            # Also records the means, variances and Kelman gain after updating the Kalman Step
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



            participantData = {'MturkID': self.mturkID, 
                               'trial': trial, 
                               'Prob_A': round(self.prob_A, 3),
                               'userchoice': userChoice,
                               'userchoiceCoded': 1 if userChoice == 'A' else 0,
                               'user_max_rate': user_max_rate,
                               'modelchoice': self.choice_Model,
                               'modelchoiceCoded': 1 if self.choice_Model == 'A' else 0,
                               'model_max_rate': model_max_rate,
                               'modelWasSyncUser': modelWasSyncUser,
                               'Reward_User_Received': reward,
                               'Mean_A': round(self.means["A"], 1),
                               'Mean_B': round(self.means["B"], 1),
                               'Variance_A': round(self.variances["A"], 1),
                               'Variance_B': round(self.variances["B"], 1),
                               'K_Gain': round(k_gain, 5)}
            
            kalman_data_model.insert_data(mturkID=self.mturkID, trial=trial, data=participantData)
            
            self.lastChoice_Model = self.choice_Model
            self.lastChoice_User = userChoice
            
            
            if trial == self.TRIALS:
                parent_folder = "Exp1_ExtraModels_Results"
                os.makedirs(parent_folder, exist_ok=True)  # Create the parent folder
                
                #parent_folder_condition = os.path.join(parent_folder, self.condition)       
                #os.makedirs(parent_folder_condition, exist_ok=True)

                kalman_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder}/KalmanFilter_data_S1.csv",participant_ID=self.userID, condition=self.condition)
                #kalman_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/KalmanFilter_Inc.csv",participant_ID=self.userID, condition=self.condition)
                #kalman_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/KalmanFilter_Dec.csv",participant_ID=self.userID, condition=self.condition)



if __name__ == "__main__":

    kalman_data_model = KalmanFilterModel()

    # userDecisions = "NUP_DCI_NPD_NIC_FP_User_Data.csv"
    # #userDecisions = "NUP_DCD_NPD_NIC_FP_User_Data.csv"

    # #userDecisions = "UPIBL_DCI_NPD_IC_FP_User_Data.csv"
    # #userDecisions = "UPIBL_DCD_NPD_IC_FP_User_Data.csv"

    # all_data = pd.read_csv(os.path.join(DATA_FILE, userDecisions))

    # userDetails = "NUP_DCI_NPD_NIC_FP_User_Details.csv"
    # #userDetails = "NUP_DCD_NPD_NIC_FP_User_Details.csv"

    # #userDetails = "UPIBL_DCI_NPD_IC_FP_User_Details.csv"
    # #userDetails = "UPIBL_DCD_NPD_IC_FP_User_Details.csv"
    
    # userDetails_data = pd.read_csv(os.path.join(DATA_FILE, userDetails))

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


            model_K = KalmanFilter(mturkID=mturk, userID=participant,totalTrials=100,condition=user_condition)
            model_K.Kalman_Filter_model(participantDecisions)

            ## Delete all the data for the mturkID participant
            kalman_data_model.delete_participant_data(mturk)


               


