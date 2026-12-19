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

Participants were randomly assigned to a new condition in each phase; thus, for instance, exposure to an Increasing condition in Phase 1 did not constrain assignment in Phase 2.

> **NOTE:** `Alwasys` condition behaved in the same way as the `Present` condition from `Esperiment 1`.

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
- `StatisticalAnalysis`

> **NOTE:** The branches generally follow a similar folder structure and workflow. However, branch-specific files and features are documented in their respective branch README files. The `StatisticalAnalysis` branch has a different structure and workflow from the other branches and therefore includes a dedicated README with instructions for reproducing the statistical analyses.

# Installation

Ensure Python version 3.8 or later is installed on the server.

Clone <https://github.com/DDM-Lab/binary-choice-observability-outcomes> into a suitable location on the server.

Use `cd` to make the directory into which the repo has been cloned current.

Run `python3 -m venv venv` to create a virtual environment.

Run `source env/bin/activate` to activate the virtual environment.

Run `pip install -r requirements.txt` to install the required Python packages into the virtual environment.

Run `./run-binarytask.sh` to start the experiment. You may want to use `nohup` and/or use `&` to run this in the background.

> **NOTE:** In the case of testing and/or the addition of new fields to the database, the database needs to be deleted or renamed so that current data is not lost. 
This step needs to be performed before starting the experiment. 
The database is located in the root of the project in a folder named `instance`, this way when running the experiment, if the database doesn't exist it will be created.


# Data Files

## Participants Data

The experimental scripts record **all participant choices** at both the round and trial levels, together with decisions generated by the **IBL model(s)** (with or without model tracing). Data are written to a dedicated summary folder that is **automatically created** for each experiment if it does not already exist.

- **Experiment 1:** Uses an `SQLite` database during runtime. At the end of the task, all relevant data are automatically extracted from the database and exported as independent `CSV` files.
- **Experiment 2:** Removes the database dependency. Instead, custom **data dictionary classes** emulate the database functionality used in Experiment 1 and write data directly to `CSV` files.


Each experiment generates a summary data folder at the root of the cloned repository (`<serverCloneFolder>`):

- **Experiment 1** → `<serverCloneFolder>/binary-choice-observability-outcomes/Maria-binary-choice-Exp1`
- **Experiment 2** → `<serverCloneFolder>/binary-choice-observability-outcomes/Maria-binary-choice-Exp2`
- **Experiment 2 (Interventions Always On)** → `<serverCloneFolder>/binary-choice-observability-outcomes/Maria-binary-choice-Exp2-AllTime`

Across all experiments, participant data are stored as `CSV` files within one of the summary folders above, following a consistent directory and file hierarchy:

- `Condition_Name` (or `ExcludedParticipants`)
  - `User_Details`
    - `<mturkID>_user_details.csv`
  - `User_Data`
    - `<participantID>_user_data.csv`
  - `IBL_Data`
    - `<participantID>_ibl_data.csv`
  - `User_Behavior`
    - `<participantID>_user_behavior_data.csv`

This structure ensures consistent organization and traceability of participant-, model-, and condition-level data across experiments.
 
### CSV File Conventions

- `participantID`: Unique 6-character alphanumeric identifier per participant
- `mturkID`: MTurk identifier provided via the experiment URL (e.g., `http://<server>:5885/<mturkid>`)
- Timestamps: Recorded at the end of each trial, using the **local time of the server**

All remaining columns are documented in the corresponding **database model definitions**.

---

## Folder: `binary-choice-observability-outcomes`

This folder contains the **web-based implementation** of the experiments, built using **Python Flask**. Its main contents include:

- `static/images` — Images used by the web interface
- `templates` — `HTML` templates for all experiment pages, including:
  - Instruction and landing pages
  - Warning messages for:
    - Missing `<MTurkID>` at startup
    - Failed attention checks
    - Attempts to participate multiple times with the same `<MTurkID>`
  - Internal condition-testing pages
  - Task completion and debrief pages
- `<file_name>.py` — Core Python scripts responsible for experiment logic and communication between the backend and the HTML interface




## Folder: `Data`
*Available only in:* `Experiment2` branch

This folder contains the `CSV` data files from **Experiment 1**, which store all participant-level information collected during the study, including:

- Behavioral data from the **binary choice task**
- Experimental configuration details, such as:
  - Condition assignment
  - Button label and position mapping
  - Attention check trials and responses
  - Points earned throughout the task


# Database
*Available only in:* `Experiment1` branch

**Experiment 1** uses an **SQLite** database, implemented with **Flask-SQLAlchemy**, to record participant behavior, model decisions, and experimental manipulations. Data are organized into **five relational models**, described below.

---

## `UserDetails_Model`

Stores participant-level metadata and global task variables.  
Each participant has **one row** in this table.

| Column Name           | Data Type     | Description                                  |
|----------------------|---------------|----------------------------------------------|
| datetime             | db.DateTime   | Date and time of record creation             |
| mturkID              | db.String(50) | MTurk ID (**Primary Key**)                   |
| participantID        | db.String(50) | Participant identifier                       |
| ipAddress            | db.String(50) | IP address                                   |
| condition            | db.String(50) | Experimental condition                       |
| button_names         | db.String(50) | Button labels                                |
| nonStationaryPosition| db.String(50) | Position of the non-stationary option        |
| outcome_risky_high   | db.Integer    | High risky outcome value                     |
| trialModel           | db.Integer    | Trial index from the IBL model               |
| currentRound         | db.Integer    | Current round                                |
| currentTrial         | db.Integer    | Current trial                                |
| att1_trial           | db.Integer    | Attention check 1 trial index                |
| att1_option          | db.String(50) | Randomized option for attention check 1      |
| att1_choice          | db.String(50) | User response for attention check 1          |
| att2_trial           | db.Integer    | Attention check 2 trial index                |
| att2_option          | db.String(50) | Randomized option for attention check 2      |
| att2_choice          | db.String(50) | User response for attention check 2          |
| time_att_questions   | Boolean       | Indicates attention-check trial              |
| points               | db.Integer    | Total accumulated points                     |

---

## `UserData_Model`

Records **trial-level participant data**.  
Each participant has **one row per trial**.

| Column Name            | Data Type     | Description                                      |
|-----------------------|---------------|--------------------------------------------------|
| datetime              | db.DateTime   | Date and time                                    |
| id                    | db.Integer    | Primary key (autoincrement)                      |
| mturkID               | db.String(50) | MTurk ID (**Foreign Key**)                       |
| trial                 | db.Integer    | Trial number                                     |
| userChoice            | db.String(50) | Participant choice                               |
| statOutcome           | db.Integer    | Outcome of stationary option                     |
| nonStatOutcome        | db.Integer    | Outcome of non-stationary option                 |
| probStat              | db.Float      | Probability of stationary outcome                |
| probNonStat           | db.Float      | Probability of non-stationary outcome            |
| userChoosedMaxChoice  | db.Integer    | Whether user chose the optimal option            |
| userAcc               | db.Float      | User accuracy (optimal choice)                   |
| userAcc_STD           | db.Float      | Standard deviation of user accuracy              |
| experienceEV_A        | db.Float      | Experienced EV of stationary option              |
| experienceEV_B        | db.Float      | Experienced EV of non-stationary option          |

---

## `IBLdata_Model`

Stores **IBL model outputs** (with or without tracing).  
Each participant has **multiple rows per trial**, one for each evaluated option and internal model state.

| Column Name              | Data Type     | Description                                      |
|--------------------------|---------------|--------------------------------------------------|
| datetime                 | db.DateTime   | Date and time                                    |
| id                       | db.Integer    | Primary key (autoincrement)                      |
| mturkID                  | db.String(50) | MTurk ID (**Foreign Key**)                       |
| trial                    | db.Integer    | Trial number                                     |
| option                   | db.String(50) | Option evaluated                                 |
| outcome                  | db.Integer    | Outcome value                                    |
| modelChoice              | db.String(50) | Model-selected option                            |
| userChoice               | db.String(50) | Participant-selected option                     |
| modelWasSyncUser         | db.Integer    | Model synchronized with user (binary)            |
| modelChoosedMaxChoice    | db.Integer    | Model chose optimal option                       |
| statOutcome              | db.Integer    | Stationary outcome                               |
| nonStatOutcome           | db.Integer    | Non-stationary outcome                           |
| probStat                 | db.Float      | Probability of stationary outcome                |
| probNonStat              | db.Float      | Probability of non-stationary outcome            |
| blendedValue             | db.Float      | Blended value                                    |
| base_level_activation    | db.Float      | Base-level activation                            |
| activation_noise         | db.Float      | Activation noise                                 |
| activation               | db.Float      | Total activation                                 |
| retrieval_probability    | db.Float      | Retrieval probability                            |
| eV_Stat                  | db.Float      | Expected value (stationary)                      |
| eV_NonStat               | db.Float      | Expected value (non-stationary)                  |
| modelAcc_Sync            | db.Float      | Accuracy when synchronized with user             |
| modelAcc_Sync_STD        | db.Float      | STD of synchronized accuracy                    |
| modelAcc_Max             | db.Float      | Accuracy when choosing optimal option            |
| modelAcc_Max_STD         | db.Float      | STD of optimal-choice accuracy                  |

---

## `UserBehavior_Model`

Summarizes **participant behavior before and after** the change in the optimal option.  
Each participant has **one row** in this table.

| Column Name    | Data Type     | Description                                     |
|----------------|---------------|-------------------------------------------------|
| datetime       | db.DateTime   | Date and time                                   |
| id             | db.Integer    | Primary key (autoincrement)                     |
| mturkID        | db.String(50) | MTurk ID (**Foreign Key**)                      |
| max_before     | db.Float      | Maximum rate before midpoint                    |
| max_after      | db.Float      | Maximum rate after midpoint                     |
| type_behavior  | db.String(50) | Classified behavior type                        |

---

## `DynamicThreshold_Model`

Stores **dynamic intervention thresholds**, computed using moving windows of 10 trials.  
Each participant has **multiple rows** in this table.

| Column Name        | Data Type     | Description                                      |
|-------------------|---------------|--------------------------------------------------|
| datetime           | db.DateTime   | Date and time                                    |
| id                 | db.Integer    | Primary key (autoincrement)                      |
| mturkID            | db.String(50) | MTurk ID (**Foreign Key**)                       |
| trial              | db.Integer    | Trial number                                     |
| model_acc          | db.Float      | Model accuracy (condition-specific)              |
| participant_std    | db.Float      | Participant accuracy standard deviation          |
| threshold          | db.Float      | Computed intervention threshold                  |

---

## Relationships

- `mturkID` serves as the primary relational key:
  - `UserDetails_Model` → `UserData_Model` (1:N)
  - `UserDetails_Model` → `IBLdata_Model` (1:N)
  - `UserDetails_Model` → `UserBehavior_Model` (1:1)
  - `UserDetails_Model` → `DynamicThreshold_Model` (1:N)
    
	
	
	
	


# In-Memory Data Dictionary (Database Emulation)

In **Experiment 2**, the relational database used in Experiment 1 is replaced by an **in-memory data dictionary architecture** that emulates core database functionality. 
This design preserves the same logical data structure (tables, primary keys, and relationships) while avoiding runtime database dependencies.

Each “model” corresponds to a **logical table**, implemented as a Python class backed by nested dictionaries. 
Data are indexed primarily by `mturkID`, mimicking foreign-key relationships, and are timestamped upon insertion. 
At the end of an experiment, all data can be **exported to CSV**, ensuring compatibility with the analysis pipeline used in Experiment 1.

**Design Principles:**

- **Table abstraction:** Each class represents a database table.
- **Primary key emulation:** `mturkID` acts as the main identifier across models.
- **Row granularity:** Data are stored either per participant or per trial/block-trial.
- **Database-like operations:** Insert, update, search, delete, and export methods are provided.
- **Persistence via CSV:** Data are written to disk at task completion.

---

## `TrialDetails_User`

Temporary container for **trial-level runtime state**.

- Stores intermediate task variables during execution
- Indexed by `mturkID`
- Supports insert, update, search, and deletion
- Used internally and not intended as a persistent data store

---

## `UserDetails_Model`

Emulates a **participant-level metadata table**.

- One record per participant
- Stores condition assignment, identifiers, task parameters, and timestamps
- Provides utilities to:
  - Update participant metadata
  - Count participants per condition
  - Export participant details to CSV

Equivalent to the `UserDetails_Model` table in Experiment 1.

---

## `UserData_Model`

Emulates a **trial-level user data table**.

- One record per participant per block–trial
- Indexed by `mturkID → block_trial`
- Stores choices, outcomes, probabilities, and accuracy metrics
- Supports:
  - Range queries over trial intervals
  - Reverse lookup by `participantID`
  - CSV export with participant and condition metadata

---

## `IBLdata_Model`

Emulates the **IBL model output table**.

- Multiple records per trial (one per evaluated option/model state)
- Stores:
  - Model predictions and synchronization with user behavior
  - Expected values and accuracy measures
  - Internal IBL metrics (e.g., blended values)
- Supports trial-range queries and CSV export

This class replaces the high-frequency IBL logging previously handled by SQL.

---

## `UserBehavior_Model`

Emulates a **behavior summary table**.

- One record per participant per block
- Stores behavioral metrics before and after the change point
- Used to classify participant adaptation patterns
- Exported as a compact CSV summary

---

## `DynamicThreshold_Model`

Emulates a **dynamic intervention threshold table**.

- Multiple records per participant
- Computed over moving windows of trials
- Stores model accuracy, participant variability, and threshold values
- Used to support model-guided interventions

---

## `FittingMetric_Model`

Emulates a **model-fitting metrics table**.

- Stores goodness-of-fit measures (e.g., MSE, RMSE) across decay parameters
- Indexed by `mturkID → decay_value`
- Supports CSV export for offline model comparison

---

## Relationship Emulation

Although no explicit foreign keys exist, relationships are enforced logically:

- `mturkID` links all models (participant-level join key)
- Trial-based models nest records under participant identifiers
- Exported CSV files preserve relational structure for downstream analysis

---

## Rationale

This in-memory data dictionary approach:
- Simplifies deployment and runtime dependencies
- Preserves schema compatibility with Experiment 1
- Enables fast access during real-time interventions
- Maintains reproducibility through structured CSV exports	
	
	
	
	
# A Tour of the Code

This project is implemented as a **Flask-based web application** composed of Python source files and a set of HTML templates located in the `templates/` directory. 

---

## Python Files

> **NOTE:** Files description is done in the order that you should use to "see" how each of them comunicates with each other.

### `run.py`
Serves as the main entry point for launching the web server. 
It handles database initialization and starts the Flask application in an online/deployment-ready mode.

> For convenience we have added some commented code that allows for local testing using for instance [Visual Studio Code](https://code.visualstudio.com/), this code needs to be commented when running in a server since a different process is used, refer to `Installation` section for more details.

---

### `app.py`
Defines and configures the Flask application. 

This file initializes the app, loads configuration settings, and connects the application to the database in Experiment 1 or the in-memory data dictionary architecture emulating the database in Experiment 2.

> This script is called inside `run.py`

---



### `database.py`
Contains the **database model definitions** and helper functions for inserting new records into each table. 

This file defines the schema used to store participant data, model outputs, and behavioral metrics.


> Please refer to the `Database` and `In-memory data dictionary` sections for more details.

> This script is called inside `app.py`

---

### `binarytask.py`
Implements the **core experimental logic**. This file:
- Defines all application routes
- Generates unique `participantID` values
- Assigns experimental conditions
- Maintains an `IBL agent` instance for each participant to track model state throughout the task
- Generates the fitting process in Experiment 2 for each participant data (refer to Model-Fitting Procedure section for more details)

The `IBL agent` used here is an instance of the `IBL_Model` class defined in `ibl_model.py`.

> This script is called inside `app.py`

---

### `ibl_model.py`
Implements the **Instance-Based Learning (IBL) model** and related computations. This file includes:
- `runFitModel()` for model-tracing execution using user behavior data
- `runGeneralModel()` for running the model with generic parameters (no model-fitting)
- Functions for computing user and model accuracy
- Behavioral classification logic
- Utilities for updating the database or in-memory data dictionary and exporting data to CSV files

> This script is called inside `binarytask.py`

---

### `forms.py`
Manages all **task text and interface logic**, including:
- Dynamic assignment of button labels (`A/B` or `B/A`)
- Feedback text shown to participants
- Question prompts for both decision trials and attention checks

> This script is called inside `binarytask.py`

---

## HTML Templates (`templates/`)

### `layout.html`
Defines the **shared layout** used by all pages, including page titles, body structure, and CSS styling.

---

### `index.html`
Displays the **initial instruction page** shown to participants before the experiment begins.

---

### `task.html`
The main experiment interface, displayed repeatedly while participants complete the decision-making trials.

---

### `thank_you.html`
Displayed upon task completion. Participants are redirected from this page to **Qualtrics** to complete the post-experiment questionnaire.

---

### `no_mturk.html`
Shown when a participant attempts to access the experiment without providing a valid `mturkID` in the URL.

---

### `user_exists.html`
Displayed when a participant attempts to repeat the experiment using an `mturkID` that already exists in the database.

---

### `attention_check_failed.html`
Displayed when a participant fails the two embedded attention checks during the experiment.




## `Model-Fitting Procedure`

The **model-fitting procedure**, also referred to as **parameter calibration**, aims to identify the *decay parameter* that maximizes **human–model synchronization** for each participant when using model-tracing.

The calibration process is conceptually identical across both experiments; the only difference lies in the **evaluation metric** used to select the optimal parameter.  
In **Experiment 1**, as reported in the [ICCM 2024 paper](https://mathpsych.org/presentation/1480), the **RMSE** metric was used to identify the best decay value.  
Subsequently, this choice was revised to ensure consistency across experiments and to better align with the study’s goal of maximizing **behavioral synchronization** rather than reward maximization. 
As a result, the same synchronization-based metric is now used for both experiments.

---

### Calibration Process

During calibration, an **IBL model with tracing enabled** is repeatedly executed using each participant’s behavioral data. 
Model tracing ensures that, at every decision point, the model’s predicted choice is replaced with the participant’s actual choice before proceeding to the next trial.

For each participant:

- The decay parameter is systematically varied in the range **[0.1, 3.0]**
- Increment size is **0.01**
- This yields **291 distinct decay values**, and thus **291 model executions** per participant

For each execution, a **synchronization metric (`SyncRate`)** is computed.  
The decay parameter that maximizes `SyncRate` is selected as the **best-fitting parameter** for that participant.

> In **Experiment 2** the decay from the **best-fitting parameter** is used in the **IBL-Personalized** condition to trigger interventions.

---

### Scripts Used for Model-Fitting

The following scripts support the calibration process in each experiment:

- **Experiment 1**
  - `RunFitting.py`, runs the calibration procedure using data stored in the `Data` folder at the root of the repository (in the `Experiment2` branch).

- **Experiment 2**
  - `Exp2_RunFitting.py`, Aa toy example using Experiment 2 data, with additional metrics computed during fitting.
  - `fitting_decay.py`, core fitting logic, invoked internally by `binarytask.py` during runtime of the experiment for the **IBL-Personalized** condition.
