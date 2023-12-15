import csv
import os
import numpy as np
import random
import gc
from pyibl import Agent
from sqlalchemy import and_, func, inspect
from functools import lru_cache
from pprint import pp
import math
#import sklearn.metrics
from sqlalchemy import and_, func, inspect
from sqlalchemy.exc import SQLAlchemyError
from app import db
from database import RMSE_Model, UserDetails_Model

NOISE = False
DEFAULT_UTILITY = 30   


class Fitting_IBL:
    #TRIALS = 100  # fixed parameter by the data
    
    def __init__(self, mturkID, userID, totalTrials, condition, nonStationaryPos):
        self.mturkID = mturkID
        self.userID = userID
        self.condition = condition
        self.nonStationaryPos = nonStationaryPos
        self.TRIALS = totalTrials
        

    def initializeAgent(self, decay):
        #self.runModel.cache_clear()
        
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
    
    #@lru_cache(maxsize=128)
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


            if self.choice != userChoice:
                modelWasSyncUser = 0
                self.agent.respond(outcome, userChoice)
            else:
                modelWasSyncUser = 1
                self.agent.respond(outcome)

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
            #clsprint([userChoice, 1 if userChoice == 'A' else 0 , self.choice, 1 if self.choice == 'A' else 0, user_AltRate, user_max_rate, model_AltRate, model_max_rate, modelWasSyncUser])
                
            return [userChoice, 1 if userChoice == 'A' else 0 , self.choice, 1 if self.choice == 'A' else 0, user_AltRate, user_max_rate, model_AltRate, model_max_rate, modelWasSyncUser]
        
        else:
            return "FAILED"
    
    def runFiting(self, data):
        #trials = 100

        #for p in range(0,len(data)):
        # Initialize a dictionary to store participant data
        decay_data = []

        start = 0.10
        end = 3.00
        step = 0.01
        d_values = [round(start + i * step, 2) for i in range(int((end - start) / step) + 1)]

        
        for d_value in d_values:
            # p is the data for each participant
            
            # Initialize a dictionary for each decay value
            
            for p in range(0,len(data)):
                trial = int(data[p][0])
                
                if trial == 1:## start a new trial for a new participant
                   
                    gc.collect()

                    participantData = [[] for _ in range(100)]
                
                    self.initializeAgent(decay=d_value)

                userChoice = data[p][1]
                userOutcomeStat = data[p][2]
                userOutcomeNonStat = data[p][3]

                

                trialRes = self.runModel(userChoice, userOutcomeStat, userOutcomeNonStat)
                #print(trialRes)


                # Calculate the difference between modelchoice and userchoice
                diff = trialRes[1] - trialRes[3]

                ## range starts in 0
                participantData [trial-1] = [self.mturkID, d_value, trial, trialRes[0], trialRes[1], trialRes[2], trialRes[3], trialRes[4],trialRes[5],trialRes[6], trialRes[7],trialRes[8], diff]

                if trial == 100:
                    decay_data.append(participantData)

        best_decay_value = self.calculateRMSE(decay_data)
        return best_decay_value

    def calculateRMSE(self, decay_data):
        results = []
        test = []
        min_rmse = 2 ## starts with a big value that will never be experienced
        best_decay_value = None

        for data in decay_data:
            # Extract decay value
            
            decay_value = data[0][1]  # Assuming decay is constant for each file
            
            # Extract the relevant columns
            user_choice_coded = [row[4] for row in data]
            model_choice_coded = [row[6] for row in data]
            
            # Calculate MSE for each decay
            #mse = sklearn.metrics.mean_squared_error(user_choice_coded, model_choice_coded)
            mse = self.mean_squared_error(user_choice_coded, model_choice_coded)
            rmse = math.sqrt(mse)
            
            # Append results to the list
            results.append(RMSE_Model(MturkID=self.mturkID, Decay_value=decay_value, MSE=mse, RMSE=rmse))
            test.append([decay_value, rmse])
            # Update minimum RMSE and corresponding decay value if a new minimum is found
            if rmse <= min_rmse:
                min_rmse = rmse
                best_decay_value = decay_value
        
        self.saveRMSE(results)
        self.checkRMSE()
        return best_decay_value
    
    def mean_squared_error(self, y_true, y_pred):
        # Check if the input lists are of the same length
        if len(y_true) != len(y_pred):
            raise ValueError("Input lists must have the same length")

        # Calculate the squared differences
        squared_diff = [(true - pred) ** 2 for true, pred in zip(y_true, y_pred)]

        # Calculate the mean squared error
        mse = sum(squared_diff) / len(y_true)

        return mse

    def saveRMSE(self, rmseData):
        try:

            db.session.add_all(rmseData)
            db.session.commit()

            #print("New behavior added successfully!")
        except SQLAlchemyError as e:
            db.session.rollback()  # Rollback the transaction in case of an error
            print(f"Error adding RMSE data: {str(e)}")
        finally:
            db.session.close()  # Close the session when you're done

    def checkRMSE(self):
        rmse_data1 = db.session.query(RMSE_Model, UserDetails_Model.condition, 
                                                UserDetails_Model.participantID).\
                join(UserDetails_Model, RMSE_Model.mturkID == UserDetails_Model.mturkID).\
                filter(RMSE_Model.mturkID == self.mturkID).all()
        
        rmse_data2 = db.session.query(RMSE_Model).filter(RMSE_Model.mturkID == self.mturkID).all()
        print("<<<<<<<< rmse_data1 <<<<<<<<<")
        print(rmse_data1)
        print(">>>>>>>>>>>>>>>>>")
        print(rmse_data2)
        print("<<<<<<< rmse_data2 <<<<<<<<<<")