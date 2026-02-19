# Binary Task with Observability of Change


This repository contains the full experimental code for **two online behavioral experiments** investigating adaptive decision-making in **dynamic binary choice tasks**. 
Participants repeatedly choose between a **stationary risky option** and a **non-stationary risky option** whose payoff changes gradually over time.

Both experiments are implemented in **Python (Flask)** and were deployed by [Maria José Ferreira](https://github.com/MariaJoseF) as web-based studies with participants completing **100 trials** per session under multiple experimental conditions.

## Experiment 1 — Continuous Information & Cognitive Modeling

The first experiment investigates whether **continuous informational support** (e.g., summaries of recent outcomes) enhances adaptation to environmental change. 
It also evaluates the ability of **Instance-Based Learning (IBL) cognitive models** to trace and predict individual choice behavior over time under different task dynamics, specifically comparing **improving** versus **deteriorating** environments.

**Experiment 1** employed a **2 × 2 between-subjects design**, manipulating:
- **Type of Intervention** (Present vs. Absent)
- **Direction of Change** (Increasing vs. Decreasing)

Participants were randomly assigned to one of the four experimental conditions.

> **Experiment 1 data** were collected between `10/19/2023` and `12/24/2023`.


## Experiment 2 — Model-Guided Interventions

Building on Experiment 1, the second experiment introduces **model-guided, as-needed interventions**. Generic and personalized **IBL models** monitor participant behavior in real time and deliver support only when signs of maladaptive decision-making are detected. This experiment systematically compares **fixed**, **dynamic**, and **no-intervention** thresholds, alongside variations in feedback, information cues, and personalization.

**Experiment 2** was conducted in **two phases**, each consisting of **100 decisions**:

- **Phase 1:** A between-subjects design manipulating **Direction of Change** (Increasing vs. Decreasing). Participants received feedback only on the option they selected.
- **Phase 2:** A **3 × 2 between-subjects design** manipulating:
  - **Type of Intervention** (IBL-Default vs. IBL-Personalized vs. Always)
  - **Direction of Change** (Increasing vs. Decreasing)

Participants were randomly assigned to a new condition in each phase; thus, exposure to an Increasing condition in Phase 1 did not constrain assignment in Phase 2.

> **NOTE:** Alwasys condition behaved in the same way as the Present condition from Esperiment 1.

> **Experiment 2 data** were collected between `05/07/2024` to `05/14/2024` and `12/12/2024` to `12/17/2024`.

## Research Focus
Across both experiments, the behavioral and IBL simulated data supports analyses of:
- Adaptation to **non-stationary risk**
- Differences between **improving vs. worsening environments**
- The effectiveness of **continuous vs. targeted interventions**
- The role of **personalized cognitive models** in enhancing decision performance

## Access & Deployment
The application runs on port `5885` and is accessed via:

- `http://<server>:5885/<mturkid>`
- `http://<server>:5885/home/<mturkid>`


> **Note:** The `main` branch reflects the most recent deployed version of the study, corresponding to `Exp2_InterventionAllTime`.




# Branches

- `main`
- `Experiment1`
- `Experiment2`
- `Exp2_InterventionAllTime`

> **NOTE:** Branch names are self-explanatory and generally follow a similar folder structure and workflow. Any files that are unique to a specific branch are explicitly documented below.


# Installation

Ensure Python version 3.8 or later is installed on the server.



Clone <https://github.com/DDM-Lab/binary-choice-observability-outcomes> into a suitable location on the server.

Use `cd` to make the directory into which the repo has been cloned current.

Run `python3 -m venv venv` to create a virtual environment.

Run `source env/bin/activate` to activate the virtual environment.

Run `pip install -r requirements.txt` to install the required Python packages into the virtual environment.

Run `./run-binarytask.sh` to start the experiment. You may want to use `nohup` and/or use `&` to run this in the background.

NOTE: In the case of testing and/or the addition of new fields to the database, the database needs to be deleted or renamed so that current data is not lost. This step needs to be performed before starting the experiment. The database is located in the root of the project in a folder named "instance", this way when running the experiment, if the database doesn't exist it will be created.


# Data files

The experiment will write data with all choices made in each round and trial by the participant and by the IBL model running (with or without user tracing).
This information will be stored in our database during the course of the experiment. 
At the end of the main task, the above information will be collected from the database and recorded into independent CSV files under the following folders and file structure:

- (folder in `/var/www/html/binarytask-data-<magic-number>/`)
    - Condition_Name (or ExcludedParticipants)
        - User_Details
            - `MturkID_user_details.csv`
        - User_ACC
            - `participantID_user_acc.csv`
        - IBL_Data
            - `participantID_ibl_data.csv`
        - User_Behavior
            - `participantID_user_behavior_data.csv`

  	

In these CSV files:

- `participantID` column is a unique identifier for each participant composed of 6 characters (letters and/or numbers)
- `mturkID` column is the MTurk ID supplied in the URL (eg. `http:<server>:5885/<mturkid>`)
- The timestamps are when the trial finished, and are typically in the local time of where the server is running.

The remaining columns are briefly explained in our database models.

# Database
To record all our participants, model's decisions, and manipulations, we are using an `SQLite` database created using `Flask-SQLAlchemy`.
Our data is saved across five models as described below.

**UserDetails_Model**

In this table, we save all the generic variables used during our main task.

Each participant will have only one row of data in this table.

| Column Name              | Data Type          | Description                               |
|--------------------------|--------------------|-------------------------------------------|
| datetime                 | db.DateTime        | Date and time                             |
| mturkID                  | db.String(50)      | MTurk ID (Primary Key)                    |
| participantID            | db.String(50)      | Participant ID                            |
| ipAddress                | db.String(50)      | IP Address                                |
| condition                | db.String(50)      | Condition                                 |
| button_names             | db.String(50)      | Button names                              |
| nonStationaryPosition    | db.String(50)      | Non-Stationary Position                   |
| outcome_risky_high       | db.Integer         | Outcome Risky High                        |
| trialModel               | db.Integer         | Trial from the IBL Model                  |
| currentRound             | db.Integer         | Current Round                             |
| currentTrial             | db.Integer         | Current Trial                             |
| att1_trial               | db.Integer         | Attention Check 1 Trial                   |
| att1_option              | db.String(50)      | Attention Check 1 Option Random           |
| att1_choice              | db.String(50)      | Attention Check 1 User Choice             |
| att2_trial               | db.Integer         | Attention Check 2 Trial                   |
| att2_option              | db.String(50)      | Attention Check 2 Option Random           |
| att2_choice              | db.String(50)      | Attention Check 2 User Choice             |
| time_att_questions       | Boolean            | Is Attention Check Question (True/False)	|
| points                   | db.Integer         | Total Points Accumulated                  |


**UserData_Model**

In this table, we record all the information related to the user.

Each participant will have one row of data per trial.

| Column Name              | Data Type          | Description                           |
|--------------------------|--------------------|---------------------------------------|
| datetime                 | db.DateTime        | Date and time                         |
|id						   |db.Integer			|Primary Key (Autoincrement)			|
|mturkID				   |db.String(50)		|MTurk ID (Foreign Key)					|
|trial					   |db.Integer			|Trial									|
|userChoice				   |db.String(50)		|User Choice							|
|statOutcome			   |db.Integer			|User Statistic Outcome						|
|nonStatOutcome			   |db.Integer			|User Non-Statistic Outcome					|
|probStat				   |db.Float			|User Probability of Statistic Outcome		|
|probNonStat			   |db.Float			|User Probability of Non-Statistic Outcome	|
|userChoosedMaxChoice	   |db.Integer			|User Chose Maximum Choice				|
|userAcc				   |db.Float			|User Accuracy based on Maximum Choice							|
|userAcc_STD			   |db.Float			|User Accuracy Standard Deviation		|
|experienceEV_A			   |db.Float			|User Experienced Outcome for Static Option		|
|experienceEV_B			   |db.Float			|User Experienced Outcome for Non-Static Option		|



**IBLdata_Model**

In this table, we record all the information related to the IBL model being used (with or without tracing).

Each participant will have multiple rows of data for each trial since the IBL model will assess all the blended values for each available option, and we record all of those measures in independent rows.

| Column Name           | Data Type         | Description                           |
|-----------------------|-------------------|---------------------------------------|
| datetime              | db.DateTime       | Date and time                         |
|id						|db.Integer			|Primary Key (Autoincrement)			|
|mturkID				|db.String(50)		|MTurk ID (Foreign Key)					|
|statOutcome			|db.Integer			|Model Statistic Outcome						|
|nonStatOutcome			|db.Integer			|Model Non-Statistic Outcome					|
|probStat				|db.Float			|Model Probability of Statistic Outcome		|
|probNonStat			|db.Float			|Model Probability of Non-Statistic Outcome	|
|trial					|db.Integer			|Trial									|
|modelChoice			|db.String(50)		|Model Choice							|
|userChoice				|db.String(50)		|User Choice							|
|modelWasSyncUser		|db.Integer			|Model Was Synchronized with User		|
|modelChoosedMaxChoice	|db.Integer			|Model Chose Maximum Choice				|
|option					|db.String(50)		|Option									|
|outcome				|db.Integer			|Outcome								|
|blendedValue			|db.Float			|Blended Value							|
|base_level_activation	|db.Float			|Base Level Activation					|
|activation_noise		|db.Float			|Activation Noise						|
|activation				|db.Float			|Activation								|
|retrieval_probability	|db.Float			|Retrieval Probability					|
|eV_Stat				|db.Float			|Expected Value Stationary Option					|
|eV_NonStat				|db.Float			|Expected Value Non-Stationary Option				|
|modelAcc_Sync			|db.Float			|Model Accuracy base on Model Synchronized with User			|
|modelAcc_Sync_STD		|db.Float			|Model Accuracy STD (Synchronized)		|
|modelAcc_Max			|db.Float			|Model Accuracy based on Model chosen Maximum option				|
|modelAcc_Max_STD		|db.Float			|Model Accuracy STD (Maximum)			|


**UserBehavior_Model**

In this table, we record the information related to the user behavior before and after the change of best option.

Each participant will have only one row of data in this table.


| Column Name       | Data Type         | Description                   |
|-------------------|-------------------|-------------------------------|
| datetime          | db.DateTime       | Date and time                 |
|id					|db.Integer			|Primary Key (Autoincrement)	|
|mturkID			|db.String(50)		|MTurk ID (Foreign Key)			|
|max_before			|db.Float			|Maximun rate Value Before Mid point		|
|max_after			|db.Float			|Maximun rate Value After Mid point		|
|type_behavior		|db.String(50)		|Type of User Behavior				|

**DynamicThreshold_Model**

In this table, we record the information related to the threshold to be used during the intervention.

Each participant will have multiple rows of data in this table since the `threshold` measure is done with data from moving windows of 10 trials each.

| Column Name       | Data Type         | Description                       |
|-------------------|-------------------|-----------------------------------|
| datetime          | db.DateTime       | Date and time                     |
|id					|db.Integer			|Primary Key (Autoincrement)		|
|mturkID			|db.String(50)		|MTurk ID (Foreign Key)				|
|trial				|db.Integer			|Trial								|
|model_acc			|db.Float			|Model Accuracy (based on the condition)						|
|participant_std	|db.Float			|Participant Accuracy Standard Deviation		|
|threshold			|db.Float			|Threshold							|

**Relationships:**

- `mturkID`:
  - `UserData_Model` (1:N): Stores user data associated with the MTurk ID.
  - `IBLdata_Model` (1:N): Contains data related to the IBL model for the user MTurk ID.
  - `UserBehavior_Model` (1:1): Records the user behavior data for the MTurk ID.
  - `DynamicThreshold_Model` (1:N): Manages dynamic threshold data for the MTurk ID.
 
    
# A tour of the code

There are six [Python](https://www.python.org/) files, app.py, binarytask.py, database.py, forms.py, ibl_model.py, and run.py that implement a web server using Flask. 
Additionally, there are also seven [HTML](https://developer.mozilla.org/en-US/docs/Web/HTML) template files located in the `templates` sub-directory.

The HTML templates files include web pages that show to the user, at the beginning general information regarding the task, `index.html`, the repeated page while running the experiment, `task.html`, and when they finish the task, they are redirected to [Qualtrics](https://www.qualtrics.com/) to fill in the post-experiment questionnaire, `thank_you.html`.

Additionally, users can face three extra particular situations while interacting in our experiment. One, when they are "testing" a link that does not include the `mturkID`, `no_mturk.html`.
Another one is when they are trying to repeat the experiment using an existing `mturkID ` from the database, `user_exists.html`.
Lastly, when they failed the two attention checks present at random times during the 100 trials of the experiment, `attention_check_failed.html`.

All our templates use a generic layout, `layout.html` that contains dynamic information about the title of each page, body, and CSS styles.

The Python files, `app.py` and `run.py` are where the creation of a Flask application happens, the creation of the database, and its online launching.
The `database.py` file contains our database models structure and a function on each to insert a new element into the corresponding table.

The core of our application happens in the `binarytask.py` file, where our routes are described, where we generate a unique `participantID`, assign the `condition` the participant will interact with, and where we keep an `IBL agent `object for each participant to keep track of the model progress through the experiment. It is worth noticing that this `IBL agent` is from the type `IBL_Model` declared in the `ibl_model.py` file. 

In this portion of the code, `ibl_model.py`, we have the functions responsible to create and run the IBL model when using the behavior trace of a user,`runFitModel()`, and when the model is running with its generic values, `runGeneralModel()`. Additionally, we have several other functions responsible for calculations of model and user accuracy, the type of behavior the user had during the task, saving and updating data into our tables, and lastly recording into CSV files all the information from the database.

Our last file, the `form.py` is used to manipulate the information used on our task. We have different users seeing the two buttons labels in different positions, `button1` with label `A` and `button2` with label `B` or the reverse, `button1` with label `B` and `button2` with label `A`. Plus, all the feedback we present as well as the questions (pick a button or attention check) text are manipulated with this file.
