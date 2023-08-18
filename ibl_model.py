import csv
import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime
import statistics
import numpy as np

import pyibl

NUMBER_AGENTS = 100
TRIALS = 100  # fixed parameter by the data
NOISE = 0.25
DECAY = 1.5
DEFAULT_UTILITY = 30

current_datetime = datetime.now()
formatted_datetime = current_datetime.strftime("%H-%M-%S")
# Format the date as "month_day_year"
formatted_date = current_datetime.strftime("%m_%d_%Y")
script_dir = os.path.dirname(os.path.abspath(__file__))
file_location = os.path.join(script_dir, formatted_date)
# Create the folder path if it doesn't exist
if not os.path.exists(file_location):
    os.makedirs(file_location)


DATA_FILE = os.path.join(script_dir, "dfeChange_ChoiceData.csv")
DATA_FILE_PARAMETERS = os.path.join(script_dir, "model_parms.csv")


def run(trials, conditionData, agentsNumb):

    participantAvg = [[0, 0, 0] for _ in range(
        len(set(sublist[0] for sublist in conditionData)))]

    # Create the Agents, and configure them.
    agent = pyibl.Agent(f"BT", default_utility=DEFAULT_UTILITY, decay=DECAY, noise=NOISE, default_utility_populates=True)

    # id	gender	age	trial	period	block10	block20	choice	outcome	direction	feedback	design	maxim	alter	outcomeStat	outcomeDyn
    # 0	1	    2	    3	4	    5	    6	    7	    8	    9	        10	        11	    12	    13	    14	        15

    i = 0

    data = []
    # data.append("participant_ID;direction;feedback;design;agent_ID;noise;decay;trial;participantChoice;ParticipantOutcome;ModelChoice;model_correct;blended_value_0;blended_value_1;;Outcome_0_600;base_level_activation_0_600;activation_noise_0_600;activation_0_600;retrieval_probability_0_600;;Outcome_0_250;base_level_activation_0_250;activation_noise_0_250;activation_0_250;retrieval_probability_0_250;;Outcome_1_600;base_level_activation_1_600;activation_noise_1_600;activation_1_600;retrieval_probability_1_600;;Outcome_1_500;base_level_activation_1_500;activation_noise_1_500;activation_1_500;retrieval_probability_1_500;;Outcome_1_0;base_level_activation_1_0;activation_noise_1_0;activation_1_0;retrieval_probability_1_0")
    data.append("Participant;Trial;Agent_Name;ModelChoice;participantChoice;ModelWasWrong;;Option;Outcome;BlendedValue;base_level_activation;activation_noise;activation;retrieval_probability;EV_Safe;EV_Risky;participant-choosed-max-choice")

    # saves the progress of wrong choices done by the model for all agents
    wrong_chosen = [0] * trials
    user_max_choice = [0] * trials

    # 0 for safe option; 1 for risky option
    agent.populate('0', 600)
    agent.populate('1', 600)

    agent.details = True

    if conditionData[p][9] == 'Increasing':
        outcome_risky_high = 10
    else:  # Decreasing
        outcome_risky_high = 1000

    outcome_risky_low = 0

    for trial in range(trials):

        participantChoice = conditionData[p+trial][7]
        participantOutcome = float(
            conditionData[p+trial][8]) if conditionData[p+trial][8] != 'NA' else None
        participantOutcomeStat = float(
            conditionData[p+trial][14]) if conditionData[p+trial][14] != 'NA' else None
        participantOutcomeDyn = float(
            conditionData[p+trial][15]) if conditionData[p+trial][15] != 'NA' else None
        conditionFeedback = conditionData[p][10]

        outcome = 0

        if conditionFeedback == 'Full':
            if participantChoice == '0':
                outcome = participantOutcomeStat
            else:
                outcome = participantOutcomeDyn
        else:
            outcome = participantOutcome

        # to mimic the behavior of the buttons with the options
        # sometimes risky being on the rigth button sometimes risky being on the left
        ### 0 is Safe and 1 is Risky
        if conditionOrder == 0:
            choice = agent.choose(['0', '1'])
        else:  # 1
            choice = agent.choose(['1', '0'])

        seeDetailsLastElement = agent.details[-1]

        if choice != participantChoice:
            wrong_chosen[trial] += 1
            agent.respond(outcome, participantChoice)
        else:
            agent.respond(outcome)

        # Check Expected Value for each option and see if participant choosed the one with higer value or not
        ev_Safe = (500*0.5) + (0*0.5)
        ev_Risky = (outcome_risky_high*0.5) + (outcome_risky_low*0.5)

        if ev_Safe == ev_Risky:  # Safe and Risky hadthe higher expected value
            max_rate = 1  # regardless of the user choice, he is always maximizing
            user_max_choice[trial] += 1
        elif ev_Safe > ev_Risky:  # Safe was the higher expected value
            if participantChoice == '0':  # participant choose the safe option
                max_rate = 1
                user_max_choice[trial] += 1
            else:
                max_rate = 0
        else:  # Risky was the higher expected value
            if participantChoice == '1':  # participant choose the Risky option
                max_rate = 1
                user_max_choice[trial] += 1
            else:
                max_rate = 0

        if conditionData[p][9] == 'Decreasing':
            outcome_risky_high -= 10
        elif conditionData[p][9] == 'Increasing':
            outcome_risky_high += 10

        for details in seeDetailsLastElement:
            op = details[f'DD-{agentNum}']
            bv = details['blended']
            for activation in details['activations']:
                opOut = activation['attributes'][0][1]  # gets utility
                bla = activation['base_level_activation']
                an = activation['activation_noise']
                a = activation['activation']
                rp = activation['retrieval_probability']
                data.append(
                    f"{conditionData[p+trial][0]};{trial};{agent.name};{choice};{participantChoice};{wrong_chosen[trial]};;{op};{opOut};{bv};{bla};{an};{a};{rp};{ev_Safe};{ev_Risky};{max_rate}")

    # for each trial saves the number of correct predictions the model has done for all agents
    participantAvg[i][0] = user_id
    participantAvg[i][1] = [(agentsNumb - w) for w in wrong_chosen]
    participantAvg[i][2] = user_max_choice
    i += 1

    #saveDataToFile(fileName, hasDefaultParam, data)

    return participantAvg


def saveDataToFile(fileName, hasDefaultParam, data):

    if "Partial" in fileName:
        separator = "Partial"
        parts = fileName.split(separator, 1)  # Split only once
        result_conditionName = parts[0].strip()
    elif "Full" in fileName:
        separator = "Full"
        parts = fileName.split(separator, 1)  # Split only once
        result_conditionName = parts[0].strip()
    else:
        result_conditionName = fileName

    file_path = os.path.join(file_location, result_conditionName)

    if hasDefaultParam:
        file_path = os.path.join(file_path, f'FixedParam_Decay{DECAY}')
    else:
        file_path = os.path.join(file_path, 'Personalized')

    # Create the folder path if it doesn't exist
    if not os.path.exists(file_path):
        os.makedirs(file_path)

    file_path = os.path.join(file_path, f'{fileName}_{formatted_datetime}')

    # Split the header and data rows
    header = data[0].split(';')
    rows = [row.split(';') for row in data[1:]]

    # Create a DataFrame from the rows with the header
    df = pd.DataFrame(rows, columns=header)
    df.to_csv(f"{file_path}.csv")


def calculateAverageAccuracy(dataAcc):
    # Convert the data list into a NumPy array
    data_np = np.array(dataAcc)
    # Reshape the array into 2D, where each row contains 10 sub-elements
    block_size = 10
    num_blocks = data_np.shape[1] // block_size
    reshaped_data = data_np.reshape(data_np.shape[0], num_blocks, block_size)

    # Calculate the averages along the last axis (axis=2) to get the averages of each sub-element in blocks of 10
    averages = np.mean(reshaped_data, axis=2)

    # Reshape the averages back to the original shape of data
    averages = averages.reshape(data_np.shape[0], -1)

    print(averages)

    # Calculate the average of each position of the results (average of averages)
    overall_averages = np.mean(averages, axis=0)

    print(overall_averages)
    return overall_averages


def calculateAverageMax(dataMax):
    # Convert the data list into a NumPy array
    data_np = np.array(dataMax)

    # Calculate the averages along the last axis (axis=2) to get the averages of each sub-element in blocks of 10
    averages = np.mean(data_np, axis=0)

    print(averages)
    return averages


def calculatePlotMaximizingValues(dataMaxValues, numParticipants, legend, has_Fixparam):
    # Split the data into first half and second half
    first_half_data = np.array(dataMaxValues)[:, :50]
    second_half_data = np.array(dataMaxValues)[:, 50:]

    # Calculate the mean of each element in the first half
    first_half_means = np.mean(first_half_data, axis=1)

    # Calculate the mean of each element in the second half
    second_half_means = np.mean(second_half_data, axis=1)

    #print("Average of the first 50 elements:", first_half_means)
    #print("Average of the last 50 elements:", second_half_means)

    fig, _ = plt.subplots(1, figsize=(8, 6))

    plt.xlim(0, 1)
    plt.axhline(0.5, color='k', linewidth=.5, linestyle=':')
    # Set the y-axis ticks to include 2.5
    plt.yticks([0.5] + plt.yticks()[0].tolist())

    plt.axvline(0.5, color='k', linewidth=.5, linestyle=':')
    # Set the x-axis ticks to include 2.5
    plt.xticks([0.5] + plt.xticks()[0].tolist())
    plt.ylabel("Max choice AFTER expected value turning point")
    plt.xlabel("Max choice BEFORE expected value turning point")

    merged_array = [[first_half_means[i], second_half_means[i]]
                    for i in range(len(first_half_means))]

    #plt.grid(color='k', linewidth=.5, linestyle=':')
    plt.plot(first_half_means, second_half_means, marker="o", markersize=5,
             markeredgecolor="red", markerfacecolor="green", linestyle='')

    if "Partial" in legend:
        separator = "Partial"
        parts = legend.split(separator, 1)  # Split only once
        result_conditionName = parts[0].strip()
    elif "Full" in legend:
        separator = "Full"
        parts = legend.split(separator, 1)  # Split only once
        result_conditionName = parts[0].strip()
    else:
        result_conditionName = legend

    file_path = os.path.join(file_location, result_conditionName)

    if has_Fixparam:
        file_path = os.path.join(file_path, f'FixedParam_Decay{DECAY}')
        # Create the folder path if it doesn't exist
        if not os.path.exists(file_path):
            os.makedirs(file_path)
        plt.suptitle(
            f'Fitting data over {TRIALS} rounds with noise={NOISE} and decay={DECAY} using {NUMBER_AGENTS} agents', fontsize=10)
        file_path = os.path.join(
            file_path, f'{legend}_{formatted_datetime}_Max_Rate.png')
    else:
        file_path = os.path.join(file_path, 'Personalized')
        # Create the folder path if it doesn't exist
        if not os.path.exists(file_path):
            os.makedirs(file_path)
        plt.suptitle(
            f'Fitting data over {TRIALS} rounds with Personalized noise and decay using {NUMBER_AGENTS} agents', fontsize=10)
        file_path = os.path.join(
            file_path, f'{legend}_{formatted_datetime}_Max_Rate.png')

    plt.title(f'{legend}, {numParticipants} Participants', fontsize=10)

    plt.savefig(file_path)
    plt.show()

    return merged_array


def PlotAccMaxChoices(avgPartial, stdPartial, numPartPartial, avgFull, stdFull, numPartFull, condition, has_Fixparam, legend, ylable, variable):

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


def ClassifyPlotParticipantsBahaviours(maxValues_data, condition, has_Fixparam, acc_data, numPartFull, variable):

    modified_data_maxValues = [add_typeBehavior(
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
        avg_Agile_Acc = calculateAverageAccuracy(varAgile)
        std_Agile = statistics.stdev(avg_Agile_Acc)
        plt.plot(range(10, TRIALS + 1, 10), avg_Agile_Acc,
                 label='Agile', color='red')
    else:
        avg_Agile_Acc = np.zeros(TRIALS//10)

    if len(varRigid) != 0:
        avg_Rigid_Acc = calculateAverageAccuracy(varRigid)
        std_Rigid = statistics.stdev(avg_Rigid_Acc)
        plt.plot(range(10, TRIALS + 1, 10), avg_Rigid_Acc,
                 label='Rigid', color='blue')
    else:
        avg_Rigid_Acc = np.zeros(TRIALS//10)

    if len(varFortunate) != 0:
        avg_Fortunate_Acc = calculateAverageAccuracy(varFortunate)
        std_Fortunate = statistics.stdev(avg_Fortunate_Acc)
        plt.plot(range(10, TRIALS + 1, 10), avg_Fortunate_Acc,
                 label='Fortunate', color='green')
    else:
        avg_Fortunate_Acc = np.zeros(TRIALS//10)

    if len(varClumsy) != 0:
        avg_Clumsy_Acc = calculateAverageAccuracy(varClumsy)
        std_Clumsy = statistics.stdev(avg_Clumsy_Acc)
        plt.plot(range(10, TRIALS + 1, 10), avg_Clumsy_Acc,
                 label='Clumsy', color='orange')
    else:
        avg_Clumsy_Acc = np.zeros(TRIALS//10)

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


def add_typeBehavior(sublist):
    if sublist[1][0] > 0.5 and sublist[1][1] > 0.5:
        sublist.append("Agile")
    elif sublist[1][0] > 0.5 and sublist[1][1] <= 0.5:
        sublist.append("Rigid")
    elif sublist[1][0] <= 0.5 and sublist[1][1] > 0.5:
        sublist.append("Fortunate")
    else:
        sublist.append("Clumsy")
    return sublist


def main():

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
