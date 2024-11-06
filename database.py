import pandas as pd
from datetime import datetime


class TrialDetails_User:
    def __init__(self):
        self.trialDetails_data = {}

    def insert_data(self, mturkID, data):
        if mturkID not in self.trialDetails_data:
            self.trialDetails_data[mturkID] = data


    def update_data(self, mturkID, new_data):
        if mturkID in self.trialDetails_data:
            self.trialDetails_data[mturkID].update(new_data)

    def search_data(self, mturkID):
        return self.trialDetails_data.get(mturkID, None)
    
    def delete_participant_data(self, mturkID):
        if mturkID in self.trialDetails_data:
            self.trialDetails_data.pop(mturkID)
            return True
        else:
            return False  # Participant data does not exist	

class UserDetails_Model:
    def __init__(self):
        self.userDetails_data = {}

    def insert_data(self, mturkID, data):
        if mturkID not in self.userDetails_data:
            # Adding a new item to the dictionary
            #data['date_time'] = datetime.now().strftime("%m/%d/%Y %H:%M:%S")
            data['date'] = datetime.now().strftime("%m/%d/%Y")
            data['time'] = datetime.now().strftime("%H:%M:%S.%f")

            self.userDetails_data[mturkID] = data


    def update_data(self, mturkID, new_data):
        if mturkID in self.userDetails_data:
            self.userDetails_data[mturkID].update(new_data)
            
    def search_data(self, mturkID):
        return self.userDetails_data.get(mturkID, None)
    
    def get_distinct_conditions_counts(self):
        # Initialize a dictionary to store the counts of participants per condition
        distinct_conditions_counts = {}
        
        # Iterate through the stored data
        for mturkID, data in self.userDetails_data.items():
            condition = data.get('condition')
            # Increment the count for the condition
            distinct_conditions_counts[condition] = distinct_conditions_counts.get(condition, 0) + 1
        
        return distinct_conditions_counts

    def save_Data_CSV(self, mturkID, csv_filename):
        if mturkID in self.userDetails_data:
            try:
                # Convert user_data to a list of dictionaries containing only rounds information for a specific mturkID
                data_list = [self.userDetails_data[mturkID]]
                #print(data_list)
                # Create a DataFrame from the list of dictionaries
                df = pd.DataFrame.from_dict(data_list)
                
                # Add a new column 'MturkID' containing the value from mturkID
                df['MturkID'] = mturkID

                #print(df)

                # Write DataFrame to CSV
                df.to_csv(csv_filename, index=False)
                return df['ParticipantID'][0]
            except Exception as e:
                print(f"An error occurred saving UserDetails_Model to CSV: {e} ->{mturkID}")
                return ''
        else:
            return ''  # User does not exist	

    def delete_participant_data(self, mturkID):
        if mturkID in self.userDetails_data:
            self.userDetails_data.pop(mturkID)
            return True
        else:
            return False  # Participant data does not exist

class UserData_Model:
    def __init__(self):
        self.user_data = {}

    def insert_data(self, mturkID, block_trial, data):
        if mturkID not in self.user_data:
            self.user_data[mturkID] = {}
        
        # Adding a new item to the dictionary
        #data['date_time'] = datetime.now().strftime("%m/%d/%Y %H:%M:%S")
        data['date'] = datetime.now().strftime("%m/%d/%Y")
        data['time'] = datetime.now().strftime("%H:%M:%S.%f")

        self.user_data[mturkID][block_trial] = data

    def update_data(self, mturkID, block_trial, new_data):
        if mturkID in self.user_data:
            self.user_data[mturkID][block_trial].update(new_data)
            return True
        else:
            return False  # User does not exist

    def search_data_block(self, mturkID, block_trial):
        if block_trial != None:
            return self.user_data[mturkID].get(block_trial, None)
        else:
            return self.user_data.get(mturkID, None)
        
    def get_data_by_block(self, mturkID, block_value):
        # Retrieve all trials for the given participant
        user_data = self.user_data.get(mturkID, {})
        
        # Filter data to include only those entries where 'Block' matches block_value
        filtered_data = {trial: data for trial, data in user_data.items() if data['Block'] == block_value}
        
        return filtered_data
        
    def search_by_participantID(self, participantID):
        for mturkID in self.user_data:
            for block_trial, data in self.user_data[mturkID].items():
                if data.get('ParticipantID') == participantID:
                    return mturkID
        return None  # Return None if participantID is not found

    """def search_by_range(self, mturkID, start_key, end_key):
        result = []
        if mturkID in self.user_data:
            for key in range(start_key, end_key):
                block_trial_key = "block_trial_" + str(key)
                if block_trial_key in self.user_data[mturkID]:
                    result.append(self.user_data[mturkID][block_trial_key])
        return result """

    def search_data_StartEnd(self, mturkID, block_trial_start, block_trial_end):
        # Retrieve data within the specified block_trial interval
        if mturkID in self.user_data:
            data_within_interval = {
                block_trial: data 
                for block_trial, data in self.user_data[mturkID].items()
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
        if mturkID in self.user_data:
            try:
                user_records = self.user_data[mturkID]

                #nameColumns = ['Block','Trial','UserChoice','StatOutcome']
                df = pd.DataFrame.from_dict(user_records, orient='index')
                #print(df)
                
                # Add participanID and , condition columns to the DataFrame
                df['participanID'] = participant_ID
                df['Conditon'] = condition
                
                # Write DataFrame to CSV
                df.to_csv(csv_filename, index=False)
                return True
            except Exception as e:
                print(f"An error occurred saving UserData_Model to CSV: {e} ->{mturkID}")
                return False
        else:
            return False  # User does not exist
    

    def delete_participant_data(self, mturkID):
        if mturkID in self.user_data:
            self.user_data.pop(mturkID)
            return True
        else:
            return False  # Participant data does not exist

class IBLdata_Model:
    def __init__(self):
        self.ibl_data = {}

    def insert_data(self, mturkID, block_trial, data):
        if mturkID not in self.ibl_data:
            self.ibl_data[mturkID] = {}

        # Adding a new item to the dictionary
        #data['date_time'] = datetime.now().strftime("%m/%d/%Y %H:%M:%S")
        data['date'] = datetime.now().strftime("%m/%d/%Y")
        data['time'] = datetime.now().strftime("%H:%M:%S.%f")

        self.ibl_data[mturkID][block_trial] = data

    def update_data(self, mturkID, block_trial, new_data):
        if mturkID in self.ibl_data:
            self.ibl_data[mturkID][block_trial].update(new_data)
            

    def search_data_block(self, mturkID, block_trial):
        if block_trial != None:
            return self.ibl_data[mturkID].get(block_trial, None)
        else:
            return self.ibl_data.get(mturkID, None)
	
    def search_data_StartEnd(self, mturkID, block_trial_start, block_trial_end):
        # Retrieve data within the specified block_trial interval
        if mturkID in self.ibl_data:
            data_within_interval = {
                block_trial: data 
                for block_trial, data in self.ibl_data[mturkID].items()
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
                df = pd.DataFrame.from_dict(user_records, orient='index')
                #print(df)
                
                # Add participanID and , condition columns to the DataFrame
                df['participanID'] = participant_ID
                df['Conditon'] = condition
                
                # Write DataFrame to CSV
                df.to_csv(csv_filename, index=False)
                return True
            except Exception as e:
                print(f"An error occurred saving IBLdata_Model to CSV: {e} ->{mturkID}")
                return False
        else:
            return False  # User does not exist
    

    def delete_participant_data(self, mturkID):
        if mturkID in self.ibl_data:
            self.ibl_data.pop(mturkID)
            return True
        else:
            return False  # Participant data does not exist

class UserBehavior_Model:
    def __init__(self):
        self.UserBehavior_data = {}

    def insert_data(self, mturkID, block, data):
        if mturkID not in self.UserBehavior_data:
            self.UserBehavior_data[mturkID] = {}
        
        # Adding a new item to the dictionary
        #data['date_time'] = datetime.now().strftime("%m/%d/%Y %H:%M:%S")
        data['date'] = datetime.now().strftime("%m/%d/%Y")
        data['time'] = datetime.now().strftime("%H:%M:%S.%f")

        self.UserBehavior_data[mturkID][block] = data

    #def update_data(self, mturkID, phase, new_data):
    #    if mturkID in self.UserBehavior_data:
    #        self.UserBehavior_data[mturkID][block].update(new_data)


    def search_data(self, mturkID, block):
        if block != None:
            return self.UserBehavior_data[mturkID].get(block, None)
        else:
            return self.UserBehavior_data.get(mturkID, None)

    def save_Data_CSV(self, mturkID, csv_filename, participant_ID, condition):
        if mturkID in self.UserBehavior_data:
            try:
                user_records = self.UserBehavior_data[mturkID]
                df = pd.DataFrame.from_dict(user_records, orient='index')
                #print(df)
                
                # Add participanID and , condition columns to the DataFrame
                df['participanID'] = participant_ID
                df['Conditon'] = condition
                
                # Write DataFrame to CSV
                df.to_csv(csv_filename, index=False)
                return True
            except Exception as e:
                print(f"An error occurred saving UserBehavior_Model to CSV: {e} ->{mturkID}")
                return False
        else:
            return False  # User does not exist
    

    def delete_participant_data(self, mturkID):
        if mturkID in self.UserBehavior_data:
            self.UserBehavior_data.pop(mturkID)
            return True
        else:
            return False  # Participant data does not exist	

class DynamicThreshold_Model:
    def __init__(self):
        self.dynamicThreshold_data = {}

    def insert_data(self, mturkID, block_trial, data):
        if mturkID not in self.dynamicThreshold_data:
            self.dynamicThreshold_data[mturkID] = {}

        # Adding a new item to the dictionary
        #data['date_time'] = datetime.now().strftime("%m/%d/%Y %H:%M:%S")
        data['date'] = datetime.now().strftime("%m/%d/%Y")
        data['time'] = datetime.now().strftime("%H:%M:%S.%f")

        self.dynamicThreshold_data[mturkID][block_trial] = data

    #def update_data(self, mturkID, block_trial, new_data):
    #    if mturkID in self.dynamicThreshold_data:
    #        self.dynamicThreshold_data[mturkID][block_trial].update(new_data)
            

    def search_data(self, mturkID, block_trial):
        if mturkID in self.dynamicThreshold_data:
            if block_trial != None:
                return self.dynamicThreshold_data[mturkID].get(block_trial, None)
            else:
                return self.dynamicThreshold_data.get(mturkID, None)
        else:
            return None
    
    def save_Data_CSV(self, mturkID, csv_filename, participant_ID, condition):
        if mturkID in self.dynamicThreshold_data:
            try:
                user_records = self.dynamicThreshold_data[mturkID]
                df = pd.DataFrame.from_dict(user_records, orient='index')
                #print(df)
                
                # Add participanID and , condition columns to the DataFrame
                df['participanID'] = participant_ID
                df['Conditon'] = condition
                
                # Write DataFrame to CSV
                df.to_csv(csv_filename, index=False)
                return True
            except Exception as e:
                print(f"An error occurred saving DynamicThreshold_Model to CSV: {e} ->{mturkID}")
                return False
        else:
            return False  # User does not exist
    

    def delete_participant_data(self, mturkID):
        if mturkID in self.dynamicThreshold_data:
            self.dynamicThreshold_data.pop(mturkID)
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
                
                # Add participanID and , condition columns to the DataFrame
                df['participanID'] = participant_ID
                df['Conditon'] = condition
                
                # Write DataFrame to CSV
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










###################### DATABASE implementation ######################

#from flask_sqlalchemy import SQLAlchemy
""" from sqlalchemy import Boolean,Index
from sqlalchemy.orm import relationship
from app import db
from datetime import datetime

class UserDetails_Model(db.Model):
    __tablename__ = 'user_details'

    datetime = db.Column(db.DateTime)
    mturkID = db.Column(db.String(50), primary_key=True)
    participantID = db.Column(db.String(50))
    ipAddress = db.Column(db.String(50))
    condition = db.Column(db.String(50))

    button_names = db.Column(db.String(50))
    nonStationaryPosition = db.Column(db.String(50))
    outcome_risky_high = db.Column(db.Integer)

    block = db.Column(db.Integer)
    trialModel = db.Column(db.Integer)

    att1_trial = db.Column(db.Integer)
    att1_option = db.Column(db.String(50))
    att1_choice = db.Column(db.String(50))
    att2_trial = db.Column(db.Integer)
    att2_option = db.Column(db.String(50))
    att2_choice = db.Column(db.String(50))
    time_att_questions = db.Column(Boolean)

    points = db.Column(db.Integer)

    # Create indexes for 'mturkID' and 'trial' columns
    __table_args__ = (
        Index('idx_mturkID_UserDetails', 'mturkID'),  # Index on mturkID column
        Index('idx_trial_UserDetails', 'trialModel'),  # Index on trial column
        Index('idx_block_UserDetails', 'block'),  # Index on block column
    )

    # Establish relationships with UserACC and IBLdata_Model
    user_acc_entries = relationship('UserData_Model', back_populates='user_detail')
    ibl_data_entries = relationship('IBLdata_Model', back_populates='user_detail')
    user_behavior_entries = db.relationship('UserBehavior_Model', back_populates='user_detail')
    dynamic_threshold_entries = db.relationship('DynamicThreshold_Model', back_populates='user_detail')
    rmse_model_entries = db.relationship('RMSE_Model', back_populates='user_detail')


    def __init__(self, MturkID, ParticipantID, IpAddress, Condition, Button_names, NonStationaryPosition, 
                    Outcome_risky_high, Block, TrialModel, Att1_trial, Att1_option, Att1_choice, 
                    Att2_trial, Att2_option, Att2_choice, Time_att, Points):
            self.datetime = datetime.now()
            self.mturkID = MturkID
            self.participantID = ParticipantID
            self.ipAddress = IpAddress
            self.condition = Condition
            self.button_names = Button_names
            self.nonStationaryPosition = NonStationaryPosition
            self.outcome_risky_high = Outcome_risky_high
            self.block = Block
            self.trialModel = TrialModel
            self.att1_trial = Att1_trial
            self.att1_option = Att1_option
            self.att1_choice = Att1_choice
            self.att2_trial = Att2_trial
            self.att2_option = Att2_option
            self.att2_choice = Att2_choice
            self.time_att_questions = Time_att
            self.points = Points

class UserData_Model(db.Model):
    __tablename__ = 'user_data'

    datetime = db.Column(db.DateTime)
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    mturkID = db.Column(db.String(50), db.ForeignKey('user_details.mturkID'))
    block = db.Column(db.Integer)
    trial = db.Column(db.Integer)
    userChoice = db.Column(db.String(50))
    statOutcome = db.Column(db.Integer)
    nonStatOutcome = db.Column(db.Integer)
    probStat = db.Column(db.Float)
    probNonStat = db.Column(db.Float)
    userChoosedMaxChoice = db.Column(db.Integer)
    userAltRate = db.Column(db.Integer)
    userAcc = db.Column(db.Float)
    userAcc_STD = db.Column(db.Float)
    experienceEV_A = db.Column(db.Float)
    experienceEV_B = db.Column(db.Float)

    # Create indexes for 'mturkID' and 'trial' columns
    __table_args__ = (
        Index('idx_mturkID_UserData', 'mturkID'),  # Index on mturkID column
        Index('idx_trial_UserData', 'trial'),  # Index on trial column
        Index('idx_block_UserData', 'block'),  # Index on block column
    )

    # Establish relationship with UserDetails_Model
    user_detail = relationship('UserDetails_Model', back_populates='user_acc_entries')

    def __init__(self, MturkID, Block, Trial, UserChoice, StatOutcome, NonStatOutcome, ProbStat, ProbNonStat, UserChoosedMaxChoice, UserAltRate, UserAcc, UserAcc_STD, EEV_A, EEV_B):
        self.datetime = datetime.now()
        self.mturkID = MturkID
        self.block = Block
        self.trial = Trial
        self.userChoice = UserChoice
        self.statOutcome = StatOutcome
        self.nonStatOutcome = NonStatOutcome
        self.probStat = ProbStat
        self.probNonStat = ProbNonStat
        self.userChoosedMaxChoice = UserChoosedMaxChoice
        self.userAltRate = UserAltRate
        self.userAcc = UserAcc
        self.userAcc_STD = UserAcc_STD
        self.experienceEV_A = EEV_A
        self.experienceEV_B = EEV_B

class IBLdata_Model(db.Model):
    __tablename__ = 'ibl_data'

    datetime = db.Column(db.DateTime)
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    mturkID = db.Column(db.String(50), db.ForeignKey('user_details.mturkID'))
    statOutcome = db.Column(db.Integer)
    nonStatOutcome = db.Column(db.Integer)
    probStat = db.Column(db.Float)
    probNonStat = db.Column(db.Float)
    block = db.Column(db.Integer)
    trial = db.Column(db.Integer)
    agentTime = db.Column(db.Integer)
    modelChoice = db.Column(db.String(50))
    userChoice = db.Column(db.String(50))
    #lastChoice = db.Column(db.String(50))
    modelWasSyncUser = db.Column(db.Integer)
    modelChoosedMaxChoice = db.Column(db.Integer)
    modelAltRate = db.Column(db.Integer)
    #option = db.Column(db.String(50))
    #outcome = db.Column(db.Integer)
    #blendedValue = db.Column(db.Float)
    #base_level_activation = db.Column(db.Float)
    #activation_noise = db.Column(db.Float)
    #activation = db.Column(db.Float)
    #retrieval_probability = db.Column(db.Float)
    eV_Stat = db.Column(db.Float)
    eV_NonStat = db.Column(db.Float)
    modelAcc_Sync = db.Column(db.Float)
    modelAcc_Sync_STD = db.Column(db.Float)
    modelAcc_Max = db.Column(db.Float)
    modelAcc_Max_STD = db.Column(db.Float)

    blendedValueA = db.Column(db.Float)
    blendedValueB = db.Column(db.Float)

    # Create indexes for 'mturkID' and 'trial' columns
    __table_args__ = (
        Index('idx_mturkID_IBLdata', 'mturkID'),  # Index on mturkID column
        Index('idx_trial_IBLdata', 'trial'),  # Index on trial column
        Index('idx_block_IBLdata', 'block'),  # Index on block column
        # Add more indexes for other columns as needed
    )

    # Establish relationship with UserDetails_Model
    user_detail  = db.relationship('UserDetails_Model', back_populates='ibl_data_entries')

    #def __init__(self, MturkID, StatOutcome,NonStatOutcome, ProbStat, ProbNonStat, Trial, AgentTime,
        #         ModelChoice, UserChoice, ModelWasSyncUser, ModelChoosedMaxChoice, ModelAltRate, Option, 
        #         Outcome, BlendedValue, base_level_activation,activation_noise, activation, 
        #         retrieval_probability, EV_Stat, EV_NonStat, ModelAcc_Sync,ModelAcc_Max,
        #         ModelAcc_Sync_STD,ModelAcc_Max_STD):
    def __init__(self, MturkID, StatOutcome,NonStatOutcome, ProbStat, ProbNonStat, Block, Trial, AgentTime,
                 ModelChoice, UserChoice, ModelWasSyncUser, ModelChoosedMaxChoice, ModelAltRate, 
                 EV_Stat, EV_NonStat, ModelAcc_Sync,ModelAcc_Max, ModelAcc_Sync_STD,ModelAcc_Max_STD, BL_A, BL_B):
        self.datetime = datetime.now()
        self.mturkID = MturkID
        self.statOutcome = StatOutcome
        self.nonStatOutcome = NonStatOutcome
        self.probStat = ProbStat
        self.probNonStat = ProbNonStat
        self.block = Block
        self.trial = Trial
        self.agentTime = AgentTime
        self.modelChoice = ModelChoice
        self.userChoice = UserChoice
        self.modelWasSyncUser = ModelWasSyncUser
        self.modelChoosedMaxChoice = ModelChoosedMaxChoice
        self.modelAltRate = ModelAltRate
        #self.option = Option
        #self.outcome = Outcome
        #self.blendedValue = BlendedValue
        #self.base_level_activation = base_level_activation
        #self.activation_noise = activation_noise
        #self.activation = activation
        #self.retrieval_probability = retrieval_probability
        self.eV_Stat = EV_Stat
        self.eV_NonStat = EV_NonStat
        self.modelAcc_Sync = ModelAcc_Sync
        self.modelAcc_Max = ModelAcc_Max
        self.modelAcc_Sync_STD = ModelAcc_Sync_STD
        self.modelAcc_Max_STD = ModelAcc_Max_STD

        self.blendedValueA = BL_A
        self.blendedValueB = BL_B

class UserBehavior_Model(db.Model):
    __tablename__ = 'user_behavior'

    datetime = db.Column(db.DateTime)
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    mturkID = db.Column(db.String(50), db.ForeignKey('user_details.mturkID'))
    block = db.Column(db.Integer)
    max_before = db.Column(db.Float)
    max_after = db.Column(db.Float)
    type_behavior = db.Column(db.String(50))

    __table_args__ = (
        Index('idx_mturkID_UserBehavior', 'mturkID'),  # Index on mturkID column
        Index('idx_block_UserBehavior', 'block'),  # Index on block column
    )
    # Define the relationship with UserDetails_Model
    user_detail = db.relationship('UserDetails_Model', back_populates='user_behavior_entries')

    def __init__(self, mturkID, block, max_before, max_after, type_behavior):
        self.datetime = datetime.now()
        self.mturkID = mturkID
        self.block = block
        self.max_before = max_before
        self.max_after = max_after
        self.type_behavior = type_behavior

class DynamicThreshold_Model(db.Model):
    __tablename__ = 'dynamic_threshold'

    datetime = db.Column(db.DateTime)
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    mturkID = db.Column(db.String(50), db.ForeignKey('user_details.mturkID'))
    block = db.Column(db.Integer)
    trial = db.Column(db.Integer)
    model_acc = db.Column(db.Float)
    user_acc = db.Column(db.Float)

        # Create indexes for 'mturkID' and 'trial' columns
    __table_args__ = (
        Index('idx_mturkID_DynamicThreshold', 'mturkID'),  # Index on mturkID column
        Index('idx_trial_DynamicThreshold', 'trial'),  # Index on trial column
        Index('idx_block_DynamicThreshold', 'block'),  # Index on block column
    )

    # Establish relationship with UserDetails_Model
    user_detail = relationship('UserDetails_Model', back_populates='dynamic_threshold_entries')

    def __init__(self, MturkID, Model_Acc, User_Acc, Block, Trial):
        self.datetime = datetime.now()
        self.mturkID = MturkID
        self.model_acc = Model_Acc
        self.user_acc = User_Acc
        self.block = Block
        self.trial = Trial


class RMSE_Model(db.Model):
    __tablename__ = 'rmse_model'

    datetime = db.Column(db.DateTime)
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    mturkID = db.Column(db.String(50), db.ForeignKey('user_details.mturkID'))
    decay_value = db.Column(db.Float)
    mse = db.Column(db.Float)
    rmse = db.Column(db.Float)

        # Create indexes for 'mturkID' and 'trial' columns
    __table_args__ = (
        Index('idx_mturkID_RMSE_Model', 'mturkID'),  # Index on mturkID column
    )

    # Establish relationship with UserDetails_Model
    user_detail = relationship('UserDetails_Model', back_populates='rmse_model_entries')

    def __init__(self, MturkID, Decay_value, MSE, RMSE):
        self.datetime = datetime.now()
        self.mturkID = MturkID
        self.decay_value = Decay_value
        self.mse = MSE
        self.rmse = RMSE
 """