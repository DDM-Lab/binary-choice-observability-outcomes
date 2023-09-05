import csv
import os
import numpy as np
from pyibl import Agent
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import and_, func, inspect
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm.exc import NoResultFound
from app import db
from database import UserDetails_Model, UserACC_Model, IBLdata_Model,UserBehavior_Model,DynamicThreshold_Model


NOISE = 0.25
DECAY = 0.5
DEFAULT_UTILITY = 30   
TRIALS = 20  # fixed parameter by the data

class IBL_Model:
    
    def __init__(self, mturkID, userID, condition, nonStationaryPos):
        self.mturkID = mturkID
        self.userID = userID
        self.condition = condition
        self.nonStationaryPos = nonStationaryPos
        self.agent = Agent(f"BT_AB", default_utility=DEFAULT_UTILITY,decay=DECAY, noise=NOISE, default_utility_populates=True)

        self.agent.details = True
        self.agent.reset()
        self.agent.populate('A', 1200)
        self.agent.populate('B', 1200)
    



    def runFitModel(self, mturk_id, userChoice, userOutcomeStat, userOutcomeNonStat,probStat, probNonStat):

        user_detail_instance = UserDetails_Model.query.filter_by(mturkID=mturk_id).first()
        if user_detail_instance:
            trial_number = user_detail_instance.trialModel
            nonStationaryPos = user_detail_instance.nonStationaryPosition
            #mturk_id = user_detail_instance.mturkID
            outcome_risky_high = user_detail_instance.outcome_risky_high
            condition = user_detail_instance.condition
            #print(f"The trial number for {mturk_id} is: {trial_number} and is nonStationaryPos is: {nonStationaryPos}")


            if trial_number < TRIALS:
                if userChoice == 'A':
                    outcome = userOutcomeStat
                else:
                    outcome = userOutcomeNonStat

                # to mimic the behavior of the buttons with the options
                # sometimes risky being on the rigth button sometimes risky being on the left
                # A is Safe and B is Risky
                if nonStationaryPos == "Right":
                    choice = self.agent.choose(['A', 'B'])
                else:  # B
                    choice = self.agent.choose(['B', 'A'])

                seeDetailsLastElement = self.agent.details[-1]

                if choice != userChoice:
                    modelWasSyncUser = 0
                    self.agent.respond(outcome, userChoice)
                else:
                    modelWasSyncUser = 1
                    self.agent.respond(outcome)

                # Check Expected Value for each option and see if participant choosed the one with higer value or not
                ev_Safe = (500*0.5) + (0*0.5)
                ev_Risky = (outcome_risky_high*0.5) + (0*0.5)

                if ev_Safe == ev_Risky:  # Safe and Risky hadthe higher expected value
                    max_rate = 1  # regardless of the user choice, he is always maximizing
                elif ev_Safe > ev_Risky:  # Safe was the higher expected value
                    if userChoice == 'A':  # participant choose the safe option
                        max_rate = 1
                    else:
                        max_rate = 0
                else:  # Risky was the higher expected value
                    if userChoice == 'B':  # participant choose the Risky option
                        max_rate = 1
                    else:
                        max_rate = 0

                if '_DCD_' in condition:
                    outcome_risky_high -= 10
                elif '_DCI_' in condition:
                    outcome_risky_high += 10

                

                for details in seeDetailsLastElement:
                    op = details[f'BT_AB']
                    bv = details['blended']
                    for activation in details['activations']:
                        opOut = activation['attributes'][0][1]  # gets utility
                        bla = activation['base_level_activation']
                        an = activation['activation_noise']
                        a = activation['activation']
                        rp = activation['retrieval_probability']

                        self.saveIBLdata(mturk_id, userOutcomeStat, userOutcomeNonStat, probStat, probNonStat,
                    trial_number, choice, userChoice, modelWasSyncUser, max_rate, op, opOut, bv,
                    bla, an, a, rp, ev_Safe, ev_Risky, None)

                modelACC, participantACC, modelSTD, participantSTD = self.calculateACC(trial_number, mturk_id, (False if 'NUPIBL_' in condition else True))
                print(f"Model ACC = {modelACC}, Participant ACC = {participantACC}")
                
                if modelACC is not None:
                    self.saveModelAcc(mturk_id, trial_number, modelACC)

                if participantACC is not None:
                    self.saveUserACC(mturk_id, trial_number, participantACC)
        
                    if 'NUPIBL_' in condition: 
                        if '_PDF_' in condition:
                            self.saveUserModelThreshold(mturk_id, trial_number, participantACC, participantSTD, 0.6)
                        else:# _PDD_ condition
                            self.saveUserModelThreshold(mturk_id, trial_number, participantACC, participantSTD, (0.6 + participantSTD))
                    else:# UPIBL_ condition
                        if '_PDF_' in condition:
                            self.saveUserModelThreshold(mturk_id, trial_number, modelACC, modelSTD, 0.6)
                        else:
                            self.saveUserModelThreshold(mturk_id, trial_number, modelACC, modelSTD, (0.6 + modelSTD))


            trial_number += 1
            self.update_trial_RiskyOutcome_for_mturkID(mturk_id, trial_number, outcome_risky_high)

            if trial_number == TRIALS:
                #saveDataToFile()

                user_max_choice = self.getUserMaxChoices(mturk_id)

                user_Behavior = self.add_typeBehavior(self.calculatePlotMaximizingValues(user_max_choice, int(trial_number/2)))
                self.saveBehavior(mturk_id, user_Behavior)

                self.save_all_data_to_files(mturk_id, "")
        else:
            print("User not found.")


    def saveIBLdata(self,MturkID, StatOutcome, NonStatOutcome, ProbStat,ProbNonStat,
                    Trial, ModelChoice, UserChoice, ModelWasSyncUser, UserChoosedMaxChoice,
                    Option, Outcome, BlendedValue, base_level_activation, activation_noise,
                    activation, retrieval_probability, EV_Safe, EV_Risky, model_acc):
        try:
            new_element = IBLdata_Model(
                MturkID=MturkID,
                StatOutcome=StatOutcome,
                NonStatOutcome=NonStatOutcome,
                ProbStat=ProbStat,
                ProbNonStat=ProbNonStat,
                Trial=Trial,
                ModelChoice=ModelChoice,
                UserChoice=UserChoice,
                ModelWasSyncUser=ModelWasSyncUser,
                UserChoosedMaxChoice=UserChoosedMaxChoice,
                Option=Option,
                Outcome=Outcome,
                BlendedValue=BlendedValue,
                base_level_activation=base_level_activation,
                activation_noise=activation_noise,
                activation=activation,
                retrieval_probability=retrieval_probability,
                EV_Safe=EV_Safe,
                EV_Risky=EV_Risky, 
                ModelAcc=model_acc
            )
            
            db.session.add(new_element)
            db.session.commit()
            inserted_data = new_element  # The data that was inserted
            success_message = 'Data inserted successfully!'
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            inserted_data = None
            success_message = f'Error: {str(e)}'

            #print(success_message)


    def calculateACC(self,trial_number, mturk_id, tracing):
        if trial_number >= 9: ## trial number starts in zero
            # calculate ACC for the last 10 elements
            
            start_trial = trial_number - 9
            end_trial = trial_number 
            modelWasSyncUser = []
            userMaximized = []
            modelChooseNonStat = []
            unique_trial = {}

            
            # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
            modelParticipant_values = db.session.query(IBLdata_Model.trial, IBLdata_Model.modelWasSyncUser, IBLdata_Model.userChoosedMaxChoice, IBLdata_Model.modelChoice).filter(and_(IBLdata_Model.mturkID == mturk_id, IBLdata_Model.trial >= start_trial, IBLdata_Model.trial <= end_trial)).order_by(IBLdata_Model.trial).all()

            # Process the retrieved instances
            for trial, model_Sync, user_Max, modelC in modelParticipant_values:

                if trial not in unique_trial:
                    unique_trial[trial] = model_Sync
                    modelWasSyncUser.append(model_Sync)
                    userMaximized.append(user_Max)
                    modelChooseNonStat.append(1 if modelC == 'B' else 0)
                    #print(f"Mturk ID: {mturk_id}, Trial: {trial}, Model was Sync with user: {model_Sync}, Participant Maximixed:{user_Max}")
            if tracing:
                return np.mean(modelChooseNonStat), np.mean(userMaximized), np.std(modelChooseNonStat), np.std(userMaximized)
            else:
                return np.mean(modelWasSyncUser), np.mean(userMaximized), np.std(modelWasSyncUser), np.std(userMaximized)
                
        else:
            return None, None, None, None


    def saveModelAcc(self,mturk_id, trial, modelACC):

        iblData_instances = IBLdata_Model.query.filter(and_(IBLdata_Model.mturkID == mturk_id, IBLdata_Model.trial == trial)).all()

        if iblData_instances:
            try:
                for element in iblData_instances:
                    element.modelAcc = modelACC
                
                db.session.commit()  # Commit the change to the database
                print("Model ACC updated successfully!")
            except SQLAlchemyError as e:
                db.session.rollback()  # Rollback the transaction in case of an error
                print(f"Error updating model ACC: {str(e)}")
        else:
            print(f"No data found with mturkID: {mturk_id} and trial: {trial}")

    def saveUserACC(self,MturkID, Trial, participantACC):
        try:
            new_element = UserACC_Model(
                MturkID=MturkID,
                trial=Trial,
                userAcc=participantACC
            )
            
            db.session.add(new_element)
            db.session.commit()
            inserted_data = new_element  # The data that was inserted
            success_message = 'Data inserted successfully!'
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            inserted_data = None
            success_message = f'Error: {str(e)}'

            #print(success_message)

    def saveUserModelThreshold(self,mturk_id, trial, acc, acc_std, threshold):
        try:
            new_element = DynamicThreshold_Model(
                MturkID=mturk_id,
                trial=trial,
                Acc=acc,
                Acc_Std=acc_std,
                threshold=threshold)

            db.session.add(new_element)
            db.session.commit()
            inserted_data = new_element  # The data that was inserted
            success_message = 'Data inserted successfully!'
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            inserted_data = None
            success_message = f'Error: {str(e)}'

            #print(success_message)

    def update_trial_RiskyOutcome_for_mturkID(self,mturk_id, new_trial_number, outcome_risky_high):
        # Retrieve the UserDetails_Model instance for the given mturkID
        user_detail_instance = UserDetails_Model.query.filter_by(mturkID=mturk_id).first()

        if user_detail_instance:
            # Update the trial attribute with the new trial number
            user_detail_instance.trialModel = new_trial_number
            user_detail_instance.outcome_risky_high = outcome_risky_high

            try:
                db.session.commit()  # Commit the change to the database
                print("Trial number updated successfully!")
            except SQLAlchemyError as e:
                db.session.rollback()  # Rollback the transaction in case of an error
                print(f"Error updating trial number: {str(e)}")
        else:
            print(f"No user found with mturkID: {mturk_id}")

    def getUserMaxChoices(self,mturk_id):
        
        user_max_choices = []
        unique_trial_user_max_choices = {}

        # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
        user_max_choices_values = db.session.query(IBLdata_Model.trial, IBLdata_Model.userChoosedMaxChoice).filter(IBLdata_Model.mturkID == mturk_id).order_by(IBLdata_Model.trial).all()


        # Process the retrieved instances
        for trial, user_max in user_max_choices_values:
            if trial not in unique_trial_user_max_choices:
                unique_trial_user_max_choices[trial] = user_max
                user_max_choices.append(user_max)
                #print(f"Mturk ID: {mturk_id}, Trial: {trial}, User Max Choices: {user_max_choices}")
        
        return user_max_choices

    def calculatePlotMaximizingValues(self,dataMaxValues, half):
        # Split the data into first half and second half
        first_half_data = np.array(dataMaxValues)[:half]
        second_half_data = np.array(dataMaxValues)[half:]

        # Calculate the mean in the first half
        first_half_means = np.mean(first_half_data)

        # Calculate the mean in the second half
        second_half_means = np.mean(second_half_data)

        print(f"Average of the first {half} elements: {first_half_means}")
        print(f"Average of the last {half} elements: {second_half_means}")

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

    def saveBehavior(self,mturkid, userbehavior):
        try:
            # Create a new UserBehavior_Model instance
            new_behavior = UserBehavior_Model(
                mturkID=mturkid,
                max_before=userbehavior[0],
                max_after=userbehavior[1],
                type_behavior=userbehavior[2]
            )

            db.session.add(new_behavior)
            db.session.commit()

            print("New behavior added successfully!")
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            print(f"Error adding new behavior: {str(e)}")


    def save_all_data_to_files(self,mturk_id, excluded):
        try:
            user_details = UserDetails_Model.query.filter_by(mturkID=mturk_id).all()
            user_acc = db.session.query(UserACC_Model, UserDetails_Model.condition, UserDetails_Model.participantID).\
            join(UserDetails_Model, UserACC_Model.mturkID == UserDetails_Model.mturkID).\
            filter(UserACC_Model.mturkID == mturk_id).all()
            
            ibl_data = db.session.query(IBLdata_Model, UserDetails_Model.condition, UserDetails_Model.participantID).\
            join(UserDetails_Model, IBLdata_Model.mturkID == UserDetails_Model.mturkID).\
            filter(IBLdata_Model.mturkID == mturk_id).all()
            
            behavior_data = db.session.query(UserBehavior_Model, UserDetails_Model.condition, UserDetails_Model.participantID).\
            join(UserDetails_Model, UserBehavior_Model.mturkID == UserDetails_Model.mturkID).\
            filter(UserBehavior_Model.mturkID == mturk_id).all()

            threshold_data = db.session.query(DynamicThreshold_Model, UserDetails_Model.condition, UserDetails_Model.participantID).\
            join(UserDetails_Model, DynamicThreshold_Model.mturkID == UserDetails_Model.mturkID).\
            filter(DynamicThreshold_Model.mturkID == mturk_id).all()

            parent_folder = "GameData"
            os.makedirs(parent_folder, exist_ok=True)  # Create the GameData parent folder

            if excluded == "excluded":
                parent_folder_condition = os.path.join(parent_folder, "ExcludedParticipants")
            else:
                parent_folder_condition = os.path.join(parent_folder, user_details[0].condition)
            
            os.makedirs(parent_folder_condition, exist_ok=True)

            data_folders = ["User_Details", "User_Acc", "IBL_Data", "User_Behavior", "Dynamic_Threshold"]

            for folder in data_folders:
                folder_path = os.path.join(parent_folder_condition, folder)
                os.makedirs(folder_path, exist_ok=True)

            with open(f"{parent_folder_condition}/User_Details/{mturk_id}_user_details.csv", "w", newline='') as fileUser:
                writer = csv.writer(fileUser)
                model_fields = inspect(UserDetails_Model).columns.keys()
                writer.writerow(model_fields)  # Write headers
                for data_entry in user_details:
                    participantID = data_entry.participantID
                    row = [getattr(data_entry, field) for field in model_fields]
                    writer.writerow(row)
            
            self.writeOnFile(f"{parent_folder_condition}/User_Acc/{participantID}_user_acc.csv", UserACC_Model.__table__.columns, user_acc)
            self.writeOnFile(f"{parent_folder_condition}/IBL_Data/{participantID}_ibl_data.csv", IBLdata_Model.__table__.columns, ibl_data)
            self.writeOnFile(f"{parent_folder_condition}/User_Behavior/{participantID}_user_behavior_data.csv", UserBehavior_Model.__table__.columns, behavior_data)
            self.writeOnFile(f"{parent_folder_condition}/Dynamic_Threshold/{participantID}_threshold_data.csv", DynamicThreshold_Model.__table__.columns, threshold_data)

            
            print(f"\nAll data saved to CSV files for {mturk_id}")
        except Exception as e:
            print(f"Error saving data: {e}")

    def writeOnFile(self,path, table, data):
        try:
            with open(path, "w", newline='') as file:
                    writer = csv.writer(file)
                    model_fields = [column.key for column in table if column.key not in ['mturkID', 'id']]
                    writer.writerow(['participantID', 'condition'] + model_fields)  # Write headers
                    for data_entry, condition, participantID in data:
                        row = [participantID, condition] + [getattr(data_entry, field) for field in model_fields]
                        writer.writerow(row)
        except Exception as e:
            print(f"Error saving data: {e}")

    
   
    """ def runFitModel(self, agent, userChoice, userOutcomeStat, userOutcomeNonStat):

        agent.details = True

        if self.trial == 0:
            agent.reset()
            agent.populate('A', 1200)
            agent.populate('B', 1200)

        if self.trial < self.TRIALS:
            if userChoice == 'A':
                outcome = userOutcomeStat
            else:
                outcome = userOutcomeNonStat

            # to mimic the behavior of the buttons with the options
            # sometimes risky being on the rigth button sometimes risky being on the left
            ### A is Safe and B is Risky
            if self.nonStationaryPos == "Right":
                choice = agent.choose(['A', 'B'])
            else:  # B
                choice = agent.choose(['B', 'A'])

            seeDetailsLastElement = agent.details[-1]

            if choice != userChoice:
                agent.respond(outcome, userChoice)
            else:
                self.model_user_sync[self.trial] += 1
                agent.respond(outcome)

            # Check Expected Value for each option and see if participant choosed the one with higer value or not
            ev_Safe = (500*0.5) + (0*0.5)
            ev_Risky = (self.outcome_risky_high*0.5) + (self.outcome_risky_low*0.5)

            if ev_Safe == ev_Risky:  # Safe and Risky hadthe higher expected value
                max_rate = 1  # regardless of the user choice, he is always maximizing
                self.user_max_choice[self.trial] += 1
            elif ev_Safe > ev_Risky:  # Safe was the higher expected value
                if userChoice == 'A':  # participant choose the safe option
                    max_rate = 1
                    self.user_max_choice[self.trial] += 1
                else:
                    max_rate = 0
            else:  # Risky was the higher expected value
                if userChoice == 'B':  # participant choose the Risky option
                    max_rate = 1
                    self.user_max_choice[self.trial] += 1
                else:
                    max_rate = 0

            if '_Dec' in self.condition:
                self.outcome_risky_high -= 10
            elif '_Inc' in self.condition:
                self.outcome_risky_high += 10

            for details in seeDetailsLastElement:
                op = details[f'BT_AB']
                bv = details['blended']
                for activation in details['activations']:
                    opOut = activation['attributes'][0][1]  # gets utility
                    bla = activation['base_level_activation']
                    an = activation['activation_noise']
                    a = activation['activation']
                    rp = activation['retrieval_probability']
                    self.data.append(f"{self.mturkID};{self.userID};{self.condition};{self.nonStationaryPos};"
                                    f"{userOutcomeStat};{userOutcomeNonStat};{self.trial};{choice};{userChoice};"
                                    f"{self.model_user_sync[self.trial]};{max_rate};;{op};{opOut};{bv};{bla};{an};"
                                    f"{a};{rp};{ev_Safe};{ev_Risky}"
                                    )

        if (self.trial + 1)>= 10:
            #calculate ACC for the last 10 elements
            self.participantACC.append(self.calculateAverage(self.model_user_sync[((self.trial +1) - 10):(self.trial + 1)]))

        self.trial += 1

        if self.trial == self.TRIALS:
            self.saveDataToFile()
            
            user_Behavior = self.add_typeBehavior(self.calculatePlotMaximizingValues(self.user_max_choice, int(self.TRIALS/2)))
            self.saveBehaviorToFile(self.participantACC, user_Behavior)

        return self.participantACC, agent


    def saveDataToFile(self):

        file_path = os.path.join(self.file_location, self.condition)
        if not os.path.exists(file_path):
            os.makedirs(file_path)

        file_path = os.path.join(file_path, f"{self.condition}.csv")

        # Split the header and data rows
        header = self.data[0].split(';')
        rows = [row.split(';') for row in self.data[1:]]

        # Create a DataFrame from the rows with the header
        df = pd.DataFrame(rows, columns=header)

        if not os.path.exists(file_path):
            # If the file doesn't exist, write DataFrame with header
            df.to_csv(file_path)
        else:
            # If the file exists, append DataFrame without writing header
            df.to_csv(file_path, mode='a', header=False)

    def saveBehaviorToFile(self, accUser, behaviorUser):

        file_path = os.path.join(self.file_location, self.condition)
        
        if not os.path.exists(file_path):
            os.makedirs(file_path)

        acc_headers = [f"Acc_{i}" for i in range(10, self.TRIALS+1)]

        data_dict = {
            "MturkID": self.mturkID,
            "ParticipantID": self.userID,
            "Condition": self.condition,
            **{acc_header: acc for acc_header, acc in zip(acc_headers, accUser)},
            "UserMaxRate_beforeHalf": behaviorUser[0],
            "UserMaxRate_afterHalf": behaviorUser[1],
            "UserTypeBehavior": behaviorUser[2]
        }

        print(data_dict)

        df = pd.DataFrame(data_dict, index=[0])

        file_path = os.path.join(self.file_location, self.condition, f"_usersAccMaxRateBehavior.csv")
        

        if not os.path.exists(file_path):
            # If the file doesn't exist, write DataFrame with header
            df.to_csv(file_path, index=False)
        else:
            # If the file exists, append DataFrame without writing header
            df.to_csv(file_path, mode='a', header=False, index=False)

    def calculateAverage(self, dataAvg):
        average = np.mean(dataAvg)
        return average



    def calculatePlotMaximizingValues(self, dataMaxValues, half):
        # Split the data into first half and second half
        first_half_data = np.array(dataMaxValues)[:half]
        second_half_data = np.array(dataMaxValues)[half:]

        # Calculate the mean in the first half
        first_half_means = np.mean(first_half_data)

        # Calculate the mean in the second half
        second_half_means = np.mean(second_half_data)

        print("Average of the first 50 elements:", first_half_means)
        print("Average of the last 50 elements:", second_half_means)

        merged_array = [first_half_means, second_half_means]

        return merged_array


    def PlotAccMaxChoices(self, avgPartial, stdPartial, numPartPartial, avgFull, stdFull, numPartFull, condition, has_Fixparam, legend, ylable, variable):

        if avgPartial != []:

            fig, (ax1, ax2) = plt.subplots(2, figsize=(8, 6))
            # Adjust the margins as needed
            plt.subplots_adjust(top=0.8, bottom=0.15)

            if variable == "Acc":
                ax1.errorbar(range(10, TRIALS + 1, 10),
                            avgPartial, yerr=stdPartial, fmt='b')
            else:
                ax1.plot(range(1, TRIALS + 1), avgPartial,  color='b')

            #ax3.plot(range(1, TRIALS+1), round_averages5, label="Part")
            # Add subtitle to the first chart
            ax1.set_title(
                f'{condition} Partial - with {numPartPartial} participants', fontsize=9)
            ax1.set_ylim([0, 1])
            ax1.set_ylabel(f"{legend}")
            ax1.set_xlabel(f"{ylable}")

        else:
            fig, (ax2) = plt.subplots(1, figsize=(8, 6))
            # Adjust the margins as needed
            plt.subplots_adjust(top=0.8, bottom=0.15)

        if variable == "Acc":
            ax2.errorbar(range(10, TRIALS + 1, 10), avgFull, yerr=stdFull, fmt='g')
        else:
            ax2.plot(range(1, TRIALS + 1), avgFull, color='g')

        #ax2.plot(range(1, TRIALS+1), round_averages5, label="Part")
        # Add subtitle to the first chart
        ax2.set_title(
            f'{condition} Full - with {numPartFull} participants', fontsize=9)
        ax2.set_ylim([0, 1])
        ax2.set_ylabel(f"{legend}")
        ax2.set_xlabel(f"{ylable}")

        if "Partial" in condition:
            separator = "Partial"
            parts = condition.split(separator, 1)  # Split only once
            result_conditionName = parts[0].strip()
        elif "Full" in condition:
            separator = "Full"
            parts = condition.split(separator, 1)  # Split only once
            result_conditionName = parts[0].strip()
        else:
            result_conditionName = condition

        file_path = os.path.join(file_location, result_conditionName)

        if has_Fixparam:
            file_path = os.path.join(file_path, f'FixedParam_Decay{DECAY}')
            # Create the folder path if it doesn't exist
            if not os.path.exists(file_path):
                os.makedirs(file_path)

            plt.suptitle(
                f'Fitting data over {TRIALS} rounds with noise={NOISE} and decay={DECAY} using {NUMBER_AGENTS} agents', fontsize=10)
            file_path = os.path.join(
                file_path, f'{condition}_{formatted_datetime}_{variable}.png')
        else:
            file_path = os.path.join(file_path, 'Personalized')
            # Create the folder path if it doesn't exist
            if not os.path.exists(file_path):
                os.makedirs(file_path)
            plt.suptitle(
                f'Fitting data over {TRIALS} rounds with Personalized noise and decay using {NUMBER_AGENTS} agents', fontsize=10)
            file_path = os.path.join(
                file_path, f'{condition}_{formatted_datetime}_{variable}.png')

        plt.tight_layout()
        plt.savefig(file_path)
        plt.show()


    def ClassifyPlotParticipantsBahaviours(self, maxValues_data, condition, has_Fixparam, acc_data, numPartFull, variable):

        modified_data_maxValues = [self.add_typeBehavior(
            sublist) for sublist in maxValues_data]

        modified_data = [[acc_data[i], modified_data_maxValues[i][2]]
                        for i in range(len(acc_data))]

        # Filter elements with 'Agile' parameter
        varAgile = [sublist[0]
                    for sublist in modified_data if sublist[-1] == 'Agile']
        # Filter elements with 'Rigid' parameter
        varRigid = [sublist[0]
                    for sublist in modified_data if sublist[-1] == 'Rigid']
        # Filter elements with 'Fortunate' parameter
        varFortunate = [sublist[0]
                        for sublist in modified_data if sublist[-1] == 'Fortunate']
        # Filter elements with 'Clumsy' parameter
        varClumsy = [sublist[0]
                    for sublist in modified_data if sublist[-1] == 'Clumsy']

        print("varAgile:", varAgile)
        print("varRigid:", varRigid)
        print("varFortunate:", varFortunate)
        print("varClumsy:", varClumsy)

        fig, _ = plt.subplots(1, figsize=(8, 6))

        if len(varAgile) != 0:
            avg_Agile_Acc = self.calculateAverageAccuracy(varAgile)
            std_Agile = statistics.stdev(avg_Agile_Acc)
            plt.plot(range(10, self.TRIALS + 1, 10), avg_Agile_Acc,
                    label='Agile', color='red')
        else:
            avg_Agile_Acc = np.zeros(self.TRIALS//10)

        if len(varRigid) != 0:
            avg_Rigid_Acc = self.calculateAverageAccuracy(varRigid)
            std_Rigid = statistics.stdev(avg_Rigid_Acc)
            plt.plot(range(10, self.TRIALS + 1, 10), avg_Rigid_Acc,
                    label='Rigid', color='blue')
        else:
            avg_Rigid_Acc = np.zeros(self.TRIALS//10)

        if len(varFortunate) != 0:
            avg_Fortunate_Acc = self.calculateAverageAccuracy(varFortunate)
            std_Fortunate = statistics.stdev(avg_Fortunate_Acc)
            plt.plot(range(10, self.TRIALS + 1, 10), avg_Fortunate_Acc,
                    label='Fortunate', color='green')
        else:
            avg_Fortunate_Acc = np.zeros(self.TRIALS//10)

        if len(varClumsy) != 0:
            avg_Clumsy_Acc = self.calculateAverageAccuracy(varClumsy)
            std_Clumsy = statistics.stdev(avg_Clumsy_Acc)
            plt.plot(range(10, self.TRIALS + 1, 10), avg_Clumsy_Acc,
                    label='Clumsy', color='orange')
        else:
            avg_Clumsy_Acc = np.zeros(self.TRIALS//10)

        # Add labels and title
        plt.ylim(0, 1)
        plt.xlabel('Trials grouped in blocks of 10')
        plt.ylabel('Average accuracy')
        plt.title(
            f'Participants accuracy per type of behavior shown in task \n {condition} - with {numPartFull} participants', fontsize=9)

        # Add legend
        plt.legend()

        if "Partial" in condition:
            separator = "Partial"
            parts = condition.split(separator, 1)  # Split only once
            result_conditionName = parts[0].strip()
        elif "Full" in condition:
            separator = "Full"
            parts = condition.split(separator, 1)  # Split only once
            result_conditionName = parts[0].strip()
        else:
            result_conditionName = condition

        file_path = os.path.join(file_location, result_conditionName)

        if has_Fixparam:
            file_path = os.path.join(file_path, f'FixedParam_Decay{DECAY}')
            # Create the folder path if it doesn't exist
            if not os.path.exists(file_path):
                os.makedirs(file_path)
            plt.suptitle(
                f'Fitting data over {TRIALS} rounds with noise={NOISE} and decay={DECAY} using {NUMBER_AGENTS} agents', fontsize=10)
            file_path = os.path.join(
                file_path, f'{condition}_{formatted_datetime}_{variable}.png')
        else:
            file_path = os.path.join(file_path, 'Personalized')
            # Create the folder path if it doesn't exist
            if not os.path.exists(file_path):
                os.makedirs(file_path)
            plt.suptitle(
                f'Fitting data over {TRIALS} rounds with Personalized noise and decay using {NUMBER_AGENTS} agents', fontsize=10)
            file_path = os.path.join(
                file_path, f'{condition}_{formatted_datetime}_{variable}.png')

        plt.plot(range(10, TRIALS + 1, 10), avg_Agile_Acc,
                label='Agile', color='red')
        plt.tight_layout()
        plt.savefig(file_path)
        # Show the plot
        plt.show()


    def add_typeBehavior(self, data_max):
        if data_max[0] > 0.5 and data_max[1] > 0.5:
            data_max.append("Agile")
        elif data_max[0] > 0.5 and data_max[1] <= 0.5:
            data_max.append("Rigid")
        elif data_max[0] <= 0.5 and data_max[1] > 0.5:
            data_max.append("Fortunate")
        else:
            data_max.append("Clumsy")
        return data_max

 """
    """ def main():

    aux1 = run(TRIALS, conditionStaPartial, NUMBER_AGENTS,
               data_parameters, "StaticPartial", has_Fixparam)
    aux_1_partIncPart = [sublist[0] for sublist in aux1]
    aux_1_AccuracyValues = [sublist[1] for sublist in aux1]
    aux_1_maximizingValues = [sublist[2] for sublist in aux1]

    aux_1_ACC = [[s / NUMBER_AGENTS for s in sublist]
                 for sublist in aux_1_AccuracyValues]
    avg_aux1_Acc = calculateAverageAccuracy(aux_1_ACC)
    std_aux1 = statistics.stdev(avg_aux1_Acc)

    aux_1_MaxVal = [[s / NUMBER_AGENTS for s in sublist]
                    for sublist in aux_1_maximizingValues]
    maxValues_aux_1 = calculatePlotMaximizingValues(
        aux_1_MaxVal, len(aux1), "StaticPartial", has_Fixparam)

    merged_array_maxValues_aux_1 = [
        [aux_1_partIncPart[i], maxValues_aux_1[i]] for i in range(len(aux_1_partIncPart))]
    ClassifyPlotParticipantsBahaviours(
        merged_array_maxValues_aux_1, "StaticPartial", has_Fixparam, aux_1_ACC, len(aux_1_ACC), "AccQuadrant")

    aux2 = run(TRIALS, conditionStaFull, NUMBER_AGENTS,
               data_parameters, "StaticFull", has_Fixparam)
    aux_2_partIncFull = [sublist[0] for sublist in aux2]
    aux_2_AccuracyValues = [sublist[1] for sublist in aux2]
    aux_2_maximizingValues = [sublist[2] for sublist in aux2]

    aux_2_ACC = [[s / NUMBER_AGENTS for s in sublist]
                 for sublist in aux_2_AccuracyValues]
    avg_aux2_Acc = calculateAverageAccuracy(aux_2_ACC)
    std_aux2 = statistics.stdev(avg_aux2_Acc)

    PlotAccMaxChoices(avg_aux1_Acc, std_aux1, len(aux1), avg_aux2_Acc, std_aux2, len(
        aux2), "Static", has_Fixparam, "Average Accuracy", "Trials grouped in blocks of 10", "Acc")

    aux_2_MaxVal = [[s / NUMBER_AGENTS for s in sublist]
                    for sublist in aux_2_maximizingValues]
    maxValues_aux_2 = calculatePlotMaximizingValues(
        aux_2_MaxVal, len(aux2), "StaticFull", has_Fixparam)
    merged_array_maxValues_aux_2 = [
        [aux_2_partIncFull[i], maxValues_aux_2[i]] for i in range(len(aux_2_partIncFull))]
    ClassifyPlotParticipantsBahaviours(
        merged_array_maxValues_aux_2, "StaticFull", has_Fixparam, aux_2_ACC, len(aux_2_ACC), "AccQuadrant")

    avgMax1 = calculateAverageMax(aux_1_MaxVal)
    avgMax2 = calculateAverageMax(aux_2_MaxVal)

    PlotAccMaxChoices(avgMax1, statistics.stdev(avgMax1), len(aux1), avgMax2, statistics.stdev(
        avgMax2), len(aux2), "Static", has_Fixparam, "Avg Maximizing Choice Rate", "Trials", "max")
    """