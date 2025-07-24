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
