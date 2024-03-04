import csv
import os
import numpy as np
import random
from pyibl import Agent
from sqlalchemy import and_, func, inspect
from sqlalchemy.exc import SQLAlchemyError
from app import db
from database import UserDetails_Model, UserData_Model, IBLdata_Model,UserBehavior_Model,DynamicThreshold_Model,RMSE_Model
from pprint import pp
import sys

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


            if '_DCD' in self.condition:
                self.outcome_risky_high -= 10
            elif '_DCI' in self.condition:
                self.outcome_risky_high += 10

            modelACC_Sync, modelACC_Max, userACC, modelSyncSTD, modelMaxSTD, userSTD = self.calculateACC()
            #print(f"Trial = {self.trial}, Model ACC Sync = {modelACC_Sync}, Model ACC Max = {modelACC_Max}, User ACC = {userACC}")

            if userACC != None:
                self.updateUserData(userACC, userSTD)

            self.trial += 1
            self.update_trial_RiskyOutcome_for_mturkID()

            self.lastChoiceUser = userChoice

            if self.trial > self.TRIALS:
                user_max_choice = self.getUserMaxChoices()
                user_Behavior = self.add_typeBehavior(self.calculateUserMaximizingValues(user_max_choice, int((self.trial-1)/2)))
                self.saveBehavior(user_Behavior)
                #self.save_all_data_to_files("")
            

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
            new_element = IBLdata_Model(
                MturkID=self.mturkID,
                StatOutcome=StatOutcome,
                NonStatOutcome=NonStatOutcome,
                ProbStat=ProbStat,
                ProbNonStat=ProbNonStat,
                Block=self.block,
                Trial=self.trial,

                AgentTime=self.agent.time,

                ModelChoice=ModelChoice,
                UserChoice=UserChoice,
                ModelWasSyncUser=ModelWasSyncUser,
                ModelChoosedMaxChoice=ModelChoosedMaxChoice,

                ModelAltRate=ModeAltRate,

                # Option=Option,
                # Outcome=Outcome,
                # BlendedValue=BlendedValue,
                # base_level_activation=base_level_activation,
                # activation_noise=activation_noise,
                # activation=activation,
                # retrieval_probability=retrieval_probability,

                EV_Stat=EV_Stat,
                EV_NonStat=EV_NonStat, 
                ModelAcc_Sync=None,
                ModelAcc_Max=None,
                ModelAcc_Sync_STD=None,
                ModelAcc_Max_STD=None,
                BL_A=BL_A,
                BL_B=BL_B
            )
            
            db.session.add(new_element)
            db.session.commit()
            #print('IBL Data inserted successfully!')
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            print(f'IBL Data Error: {str(e)} ->{self.mturkID}')
        finally:
            db.session.close()  # Close the session when you're done
        
        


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
                                                    IBLdata_Model.trial <= end_trial, 
                                                    IBLdata_Model.block == self.block)).order_by(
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
                                                    UserData_Model.trial <= end_trial,
                                                    UserData_Model.block == self.block)).order_by(
                                                        UserData_Model.trial).all()

        for trial, user_Max in user_values:
            #if trial not in unique_trial_user:
                #unique_trial_user[trial] = user_Max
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


        db.session.close()  # Close the session when you're done

        return avg_modelWasSyncUser, avg_modelChooseMax, avg_userMaximized, std_modelWasSyncUser, std_modelChooseMax, std_userMaximized
        #return round(np.mean(modelWasSyncUser), 3), round(np.mean(modelChooseMax), 3), round(np.mean(userMaximized), 3), round(np.std(modelWasSyncUser), 3),round(np.std(modelChooseMax), 3), round(np.std(userMaximized), 3)
        """ else:
            return None, round(np.mean(modelChooseMax), 3), round(np.mean(userMaximized), 3), None ,round(np.std(modelChooseMax), 3), round(np.std(userMaximized), 3)
 """


    def saveModelAcc(self, modelACC_Sync, modelACC_Max, modelSyncSTD, modelMaxSTD):

        iblData_instances = IBLdata_Model.query.filter(and_(IBLdata_Model.mturkID == self.mturkID, 
                                                            IBLdata_Model.trial == self.trial,
                                                            IBLdata_Model.block == self.block)).all()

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
                print(f"Error updating model ACC: {str(e)} ->{self.mturkID}")
            finally:
                db.session.close()  # Close the session when you're done
        else:
            print(f"No data found with mturkID: {self.mturkID} and trial: {self.trial}")

    def updateUserData(self, userACC, userSTD):
        userData_instances = UserData_Model.query.filter(and_(UserData_Model.mturkID == self.mturkID, 
                                                            UserData_Model.trial == self.trial),
                                                            UserData_Model.block == self.block).all()

        if userData_instances:
            try:
                for element in userData_instances:
                    element.userAcc = userACC
                    element.userAcc_STD = userSTD
                
                db.session.commit()  # Commit the change to the database
                #print("User ACC updated successfully!")
            except SQLAlchemyError as e:
                db.session.rollback()  # Rollback the transaction in case of an error
                print(f"Error updating user ACC: {str(e)} ->{self.mturkID}")
            finally:
                db.session.close()  # Close the session when you're done
        else:
            print(f"No data found with mturkID: {self.mturkID} and trial: {self.trial}")

    def saveUserData(self,UserChoice,StatOutcome,NonStatOutcome,ProbStat,ProbNonStat,UserMaxRate,UserAltRate,eeva, eevb):
        try:
            new_element = UserData_Model(
                MturkID=self.mturkID,
                Block=self.block,
                Trial=self.trial,
                UserChoice=UserChoice, 
                StatOutcome=StatOutcome, 
                NonStatOutcome=NonStatOutcome, 
                ProbStat=ProbStat, 
                ProbNonStat=ProbNonStat, 
                UserChoosedMaxChoice=UserMaxRate,
                UserAltRate=UserAltRate, 
                UserAcc=None, 
                UserAcc_STD=None,
                EEV_A=eeva,
                EEV_B=eevb
                
            )
            
            db.session.add(new_element)
            db.session.commit()
            #print('User Data inserted successfully!')
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            print(f'Error updating user data per round: {str(e)} ->{self.mturkID}')
        finally:
            db.session.close()  # Close the session when you're done
        

    def saveUserModelThreshold(self, model_acc, user_acc):
        try:
            new_element = DynamicThreshold_Model(
                MturkID=self.mturkID,
                Trial=self.trial,
                Model_Acc=model_acc,
                User_Acc=user_acc,
                Block=self.block)

            db.session.add(new_element)
            db.session.commit()
            #print('Data inserted successfully!')
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            print(f'Error: {str(e)} ->{self.mturkID}')
        finally:
            db.session.close()  # Close the session when you're done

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
                print(f"Error updating trial number and outcome high: {str(e)} ->{self.mturkID}")
            finally:
                db.session.close()  # Close the session when you're done
        else:
            print(f"No user found with mturkID: {self.mturkID}")

    """def getUserLastChoice(self):
        user_choices = []
        unique_trial_user_choices = {}

        # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
        user_lastchoices = db.session.query(UserData_Model.trial, 
                                                   UserData_Model.userChoice).filter(
                                                       and_(UserData_Model.mturkID == self.mturkID, 
                                                            UserData_Model.trial == self.trial-1, 
                                                       UserData_Model.block == self.block)).all()

        for trial, user_choice in user_lastchoices:
            if trial not in unique_trial_user_choices:
                unique_trial_user_choices[trial] = user_choice
                user_choices.append(user_choice)
                #print(f"Mturk ID: {mturk_id}, Trial: {trial}, User Max Choices: {user_max_choices}")
        
        return user_choices[0] """

    def getUserMaxChoices(self):
        
        user_max_choices = []
        unique_trial_user_max_choices = {}

        # Query for IBLdata_Model instances with trial within the specified range, ordered by trial
        user_max_choices_values = db.session.query(UserData_Model.trial, 
                                                   UserData_Model.userChoosedMaxChoice).filter(
                                                       and_(UserData_Model.mturkID == self.mturkID), 
                                                       UserData_Model.block == self.block).order_by(
                                                           UserData_Model.trial).all()

        for trial, user_max in user_max_choices_values:
            if trial not in unique_trial_user_max_choices:
                unique_trial_user_max_choices[trial] = user_max
                user_max_choices.append(user_max)
                #print(f"Mturk ID: {mturk_id}, Trial: {trial}, User Max Choices: {user_max_choices}")
        
        db.session.close()  # Close the session when you're done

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
            new_behavior = UserBehavior_Model(
                mturkID=self.mturkID,
                max_before=userbehavior[0],
                max_after=userbehavior[1],
                type_behavior=userbehavior[2],
                block=self.block
            )

            db.session.add(new_behavior)
            db.session.commit()

            #print("New behavior added successfully!")
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            print(f"Error adding new behavior: {str(e)} ->{self.mturkID}")
        finally:
            db.session.close()  # Close the session when you're done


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

            rmse_data = db.session.query(RMSE_Model, UserDetails_Model.condition, 
                                              UserDetails_Model.participantID).\
            join(UserDetails_Model, RMSE_Model.mturkID == UserDetails_Model.mturkID).\
            filter(RMSE_Model.mturkID == self.mturkID).all()



            



            parent_folder = "Maria-binary-choice-Exp2"
            os.makedirs(parent_folder, exist_ok=True)  # Create the GameData parent folder

            if excluded == "excluded":
                parent_folder_condition = os.path.join(parent_folder, "ExcludedParticipants")
            else:
                parent_folder_condition = os.path.join(parent_folder, user_details[0].condition)
            
            os.makedirs(parent_folder_condition, exist_ok=True)



            if self.block == 2:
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



            data_folders = ["User_Details", "User_Data", "IBL_Data", "User_Behavior", "Dynamic_Threshold", "RMSE_Model"]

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
            self.writeOnFile(f"{parent_folder_condition}/RMSE_Model/{participantID}_rmse_data.csv", 
                             RMSE_Model.__table__.columns, rmse_data)

            
            print(f"\nAll data saved to CSV files for {self.mturkID}")
        except Exception as e:
            print(f"Error saving data: {e} ->{self.mturkID}")
        finally:
            db.session.close()  # Close the session when you're done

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
            print(f"Error saving data: {e} ->{self.mturkID}")