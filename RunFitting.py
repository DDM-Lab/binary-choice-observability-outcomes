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

class Fitting_IBL:
    #TRIALS = 100  # fixed parameter by the data
    
    def __init__(self, mturkID, userID, totalTrials, condition, nonStationaryPos):
        self.mturkID = mturkID
        self.userID = userID
        self.condition = condition
        self.nonStationaryPos = nonStationaryPos
        self.TRIALS = totalTrials
        

    def initializeAgent(self, decay, hasTracing):
        
        self.hasTracing = hasTracing
        
        self.decay = decay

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
                self.choice = self.agent.choose(['A', 'B'])
            else:  # B is in the left side
                self.choice = self.agent.choose(['B', 'A'])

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


            self.trial += 1

            self.lastChoice_Model = self.choice
            self.lastChoice_User = userChoice

            #print(f'model {self.trial-1} = ')
            #print([userChoice, 1 if userChoice == 'A' else 0 , self.choice, 1 if self.choice == 'A' else 0, user_AltRate, user_max_rate, model_AltRate, model_max_rate, modelWasSyncUser])
                
            return [userChoice, 1 if userChoice == 'A' else 0 , self.choice, 1 if self.choice == 'A' else 0, user_AltRate, user_max_rate, model_AltRate, model_max_rate, modelWasSyncUser]
        
        else:
            return "FAILED"
    
    def runFiting(self, data, hasTracing):
        #trials = 100

        #for p in range(0,len(data)):
        # Initialize a dictionary to store participant data
        decay_data = []

        start = 0.10
        end = 3.00
        step = 0.01
        d_values = [round(start + i * step, 2) for i in range(int((end - start) / step) + 1)]

        try:
            for d_value in d_values:
                # p is the data for each participant
                
                # Initialize a dictionary for each decay value
                
                for p in range(0,len(data)):
                    trial = int(data[p][0])
                    
                    if trial == 1:## start a new trial for a new participant
                    
                        #gc.collect()

                        participantData = [[] for _ in range(self.TRIALS)]
                    
                        self.initializeAgent(decay=d_value, hasTracing=hasTracing)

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
        
        best_decay_value = self.calculateFittingMetric(decay_data, hasTracing)
        return best_decay_value

    def calculateFittingMetric(self, decay_data, hastracing):

        max_syncRate = -1 ## starts with a negative value that will never be experienced
        best_decay_value = None

        try:
            for data in decay_data:
                # Extract decay value
                
                decay_value = data[0][1]  # Assuming decay is constant for each file
                
                # Extract the relevant columns: user_max_rate = 8 and model_max_rate = 10
                #user_ACC = self.CalculateACC([row[8] for row in data])
                #model_ACC = self.CalculateACC([row[10] for row in data])

                model_user_SyncRate  = [row[11] for row in data]
                SyncRate = sum(model_user_SyncRate) / len(model_user_SyncRate)
                
                # Calculate MSE for each decay
                #mse = self.mean_squared_error(user_ACC, model_ACC)
                #rmse = math.sqrt(mse)
                
                new_MaxSyncRate_data = {
                    'decay_value':decay_value,
                    'SyncRate': SyncRate,
                    'tracing': hastracing
                    ##'MSE':mse, 
                    ##'RMSE':rmse,
                    ##'ACC_User': user_ACC,
                    ##'ACC_Model': model_ACC
                }

                fitting_data_model.insert_data(mturkID=self.mturkID, decay_value=decay_value, data=new_MaxSyncRate_data)
                
                
                # Update minimum RMSE and corresponding decay value if a new minimum is found
                if SyncRate >= max_syncRate:
                    max_syncRate = SyncRate
                    best_decay_value = decay_value
        except Exception as e:
            print(f"Error retrieving calculateRMSE: {e} ->{self.mturkID}")
        
        parent_folder = "Exp1_Fitting_SyncRate"
        os.makedirs(parent_folder, exist_ok=True)  # Create the GameData parent folder
        parent_folder_condition = os.path.join(parent_folder, self.condition, f'Fitting_Metric_{hastracing}')
        
        os.makedirs(parent_folder_condition, exist_ok=True)
        
        if hastracing:
            fitting_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/fitting_data_Tracing_Dec.csv",participant_ID=self.userID, condition=self.condition)
        else:
            fitting_data_model.save_Data_CSV(mturkID=self.mturkID, csv_filename=f"{parent_folder_condition}/fitting_data_NoTracing_Dec.csv",participant_ID=self.userID, condition=self.condition)

        return best_decay_value
    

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

    #userDecisions = "UPIBL_DCI_NPD_IC_FP_User_Data.csv"
    userDecisions = "UPIBL_DCD_NPD_IC_FP_User_Data.csv"
    all_data = pd.read_csv(os.path.join(DATA_FILE, userDecisions))

    #userDetails = "UPIBL_DCI_NPD_IC_FP_User_Details.csv"
    userDetails = "UPIBL_DCD_NPD_IC_FP_User_Details.csv"
    userDetails_data = pd.read_csv(os.path.join(DATA_FILE, userDetails))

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
        user_NonStatPos = general_details.iloc[0]['nonStationaryPosition']

        tracing = True

        fit = Fitting_IBL(mturkID=mturk, userID=participant,totalTrials=100,condition=user_condition, nonStationaryPos=user_NonStatPos)
        fit.runFiting(participantDecisions, tracing)

        ## Delete all the data for the mturkID participant
        fitting_data_model.delete_participant_data(mturk)