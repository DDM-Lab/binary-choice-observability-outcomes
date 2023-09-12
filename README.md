# Binary Task with Observability of Change

This is an online experiment from Carnegie Mellon University, where a player, typically recruited from Amazon Mechanical Turk, makes 100 decisions from two possible risky options, for 5 rounds each with 20 trials.
This experiment is written in Python using Flask. There are multiple conditions in this experiment, with the following manipulations: a) User Personalization, IBL model with and without user tracing; b) Personalization Dynamics, fix and dynamic threshold based on IBL model accuracy; c) Direction of Change, based on increasing and decreasing outcomes; d) Information Cues, with or without; and e) Feedback, full and partial. Note that one condition has one of the manipulations referenced above, for example, the IBL model with tracing, fix threshold, increasing change, with information cues, and full feedback.

The application is accessed through port `<portNumber>` or a web server, by pointing a modern web browser at a URL of the form `http:<server>:<portNumber>/<mturkid>` or `http:<server>:<portNumber>/home/<mturkid>` for each condition.

## Installation

Ensure Python version 3.8 or later is installed on the server.

Create an empty directory `/var/www/html/binarytask-data-<magic-number>/` where `<magic-number>` is a randomly created sequence of digits of sufficient length to make it difficult to guess. Keep this number secret. The CSV data files generated when running the experiment will be stored here.

Clone `XXXXXXXXXXXXXXXXXXXXXX` into a suitable location on the server.

Use `cd` to make the directory into which the repo has been cloned current.

Run `python3 -m venv venv` to create a virtual environment.

Run `source env/bin/activate` to activate the virtual environment.

Run `pip install -r requirements.txt` to install the required Python packages into the virtual environment.

Run `./run-binarytask.sh` to start the experiment. You may want to use `nohup` and/or use `&` to run this in the background.


## Data files

The experiment will write data for all participants, with all choices made in each round and trial by the participant and by the IBL model running (with or without user tracing). This information will be stored in our database during the course of the experiment. At the end of the main task, the above information will be collected from the database and recorded into independent CSV files under the following folders and file structure:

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

- `mturkID` column is the MTurk ID supplied in the URL (eg. `http:<server>:<portNumber>/<mturkid>`)

- The timestamps are when the trial finished, and are typically in the local time of where the server is running.


The remaining columns are briefly explained in our database models.

## Database
To record all our participants, models decisions, and manipulations we are using a `Flask-SQLAlchemy` database.
Our data is saved across 5 tables as described below.

### User Details Table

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

**Relationships:**

- `user_acc_entries`: Relationship with `UserData_Model`
- `ibl_data_entries`: Relationship with `IBLdata_Model`
- `user_behavior_entries`: Relationship with `UserBehavior_Model`
- `dynamic_threshold_entries`: Relationship with `DynamicThreshold_Model`

### UserData_Model Table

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

**Relationships:**

- `user_detail`: Relationship with `UserDetails_Model`

IBLdata_Model Table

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
|eV_Safe				|db.Float			|Expected Value Stationary Option					|
|eV_Risky				|db.Float			|Expected Value Non-Stationary Option				|
|modelAcc_Sync			|db.Float			|Model Accuracy base on Model Synchronized with User			|
|modelAcc_Sync_STD		|db.Float			|Model Accuracy STD (Synchronized)		|
|modelAcc_Max			|db.Float			|Model Accuracy based on Model chosen Maximum option				|
|modelAcc_Max_STD		|db.Float			|Model Accuracy STD (Maximum)			|

**Relationships:**

-`user_detail`: Relationship with `UserDetails_Model`
UserBehavior_Model Table

| Column Name       | Data Type         | Description                   |
|-------------------|-------------------|-------------------------------|
| datetime          | db.DateTime       | Date and time                 |
|id					|db.Integer			|Primary Key (Autoincrement)	|
|mturkID			|db.String(50)		|MTurk ID (Foreign Key)			|
|max_before			|db.Float			|Maximun rate Value Before Mid point		|
|max_after			|db.Float			|Maximun rate Value After Mid point		|
|type_behavior		|db.String(50)		|Type of User Behavior				|

**Relationships:**

-`user_detail`: Relationship with `UserDetails_Model`
DynamicThreshold_Model Table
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

-`user_detail`: Relationship with `UserDetails_Model`




## A tour of the code
