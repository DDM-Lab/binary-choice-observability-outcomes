import csv
import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime
import statistics
import numpy as np
import pyibl
import json


class IBL_Model:
    TRIALS = 20  # fixed parameter by the data

    current_datetime = datetime.now()
    formatted_datetime = current_datetime.strftime("%H-%M-%S")
    # Format the date as "month_day_year"
    formatted_date = current_datetime.strftime("%m_%d_%Y")
    script_dir = os.path.dirname(os.path.abspath(__file__))
    file_location = os.path.join(script_dir, "GameFiles")
    #file_location = os.path.join(file_location, formatted_date)
    # Create the folder path if it doesn't exist
    if not os.path.exists(file_location):
        os.makedirs(file_location)

    def __init__(self, mturkID, userID, condition, nonStationaryPos, trial=0, participantACC=None, model_user_sync=None, user_max_choice=None, data=None, outcome_risky_highv=None, outcome_risky_low=None):
        self.mturkID = mturkID
        self.userID = userID
        self.condition = condition
        self.nonStationaryPos = nonStationaryPos
        self.trial = trial
        self.participantACC = participantACC if participantACC is not None else []
        self.model_user_sync = model_user_sync if model_user_sync is not None else [0] * self.TRIALS
        self.user_max_choice = user_max_choice if user_max_choice is not None else [0] * self.TRIALS
        self.data = data if data is not None else ["MturkID;ParticipantID;Condition;NonStationaryPosition;StatOutcome;NonStatOutcome;Trial;ModelChoice;UserChoice;ModelWasSyncUser;UserChoosedMaxChoice;;Option;Outcome;BlendedValue;base_level_activation;activation_noise;activation;retrieval_probability;EV_Safe;EV_Risky"]
        self.outcome_risky_high = outcome_risky_highv if outcome_risky_highv is not None else 10
        self.outcome_risky_low = outcome_risky_low if outcome_risky_low is not None else 0


    def to_dict(self):
        # Convert instance attributes to a dictionary
        ibl_data_dict = {
            'mturkID': self.mturkID,
            'userID': self.userID,
            'condition': self.condition,
            'nonStationaryPos': self.nonStationaryPos,
            'trial': self.trial,
            'participantACC': self.participantACC,
            'model_user_sync': self.model_user_sync,
            'user_max_choice': self.user_max_choice,
            
            'data': self.data,
            'outcome_risky_high': self.outcome_risky_high,
            'outcome_risky_low': self.outcome_risky_low
        }
        return ibl_data_dict
    
    @classmethod
    def from_dict(cls, ibl_data_dict):
        #print("")
        #print("\nInside from_dict:", ibl_data_dict)  # Debug print

        # Create an instance of IBL_Model from a dictionary
        mturkID = ibl_data_dict['mturkID']
        userID = ibl_data_dict['userID']
        condition = ibl_data_dict['condition']
        nonStationaryPos = ibl_data_dict['nonStationaryPos']
        trial = ibl_data_dict['trial']
        participantACC = ibl_data_dict['participantACC']
        model_user_sync = ibl_data_dict['model_user_sync']
        user_max_choice = ibl_data_dict['user_max_choice']
        data = ibl_data_dict['data']
        outcome_risky_highv = ibl_data_dict['outcome_risky_high']
        outcome_risky_low = ibl_data_dict['outcome_risky_low']

        return cls(mturkID, userID, condition, nonStationaryPos, trial, participantACC, model_user_sync, user_max_choice, data, outcome_risky_highv, outcome_risky_low)

    def serialize_to_json(self):
        # Serialize instance to JSON string
        my_class_dict = self.to_dict()
        return json.dumps(my_class_dict)

    @classmethod
    def deserialize_from_json(cls, json_string):
        # Deserialize JSON string to instance of MyClass
        my_class_dict = json.loads(json_string)
        return cls.from_dict(my_class_dict)

    def runFitModel(self, agent, userChoice, userOutcomeStat, userOutcomeNonStat):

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