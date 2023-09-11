# Binary Task with Observability of Change

This is an online experiment from Carnegie Mellon University, where a player, typically recruited from Amazon Mechanical Turk, makes 100 decions from two possible risky options, for 5 rounds each with 20 trials.
This experiment is written in Python using Flask. There are multiple conditions in this experiment, with the following manipulations: a) User Personalization, IBL model with and without user tracing; b) Personalization Dynamics, fix and dynamic threshold base on IBL model accuracy; c) Direction of Change, based on increasing and decreasing outcomes; d) Information Cues, with or without; and e) Feedback, full and partial. Note that one condition has one of the manipulations refered above, for example, IBL model with tracing, fix threshold, increasing change, with information cues and full feedback.

The application is accessed through port <portNumber> or a web server, by pointing a modern web browser at a URL of the form http:<server>:<portNumber>/<mturkid> or http:<server>:<portNumber>/home/<mturkid> for each condition.

## Installation

Ensure Python version 3.8 or later is installed on the server.

Create an empty directory /var/www/html/binarytask-data-<magic-number>/ where <magic-number> is a randomly created sequence of digits of sufficient length to make it difficult to guess. Keep this number secret. The CSV data files generated when running the experiment will be stored here.

Clone XXXXXXXXXXXXXXXXXXXXXX into a suitable location on the server.

Use cd to make the directory into which the repo has been clone current.

Run python3 -m venv venv to create a virtual environment.

Run source env/bin/activate to activate the virtual environment.

Run pip install -r requirements.txt to install the required Python packes into the virtual environment.

Run ./run-binarytask.sh to start the experiment. You may want to use nohup and/or use & to run this in the background.


## Data files

The experiment will write data for all participant, with all choices made in each rount and trial by the participant and by the IBL model running (with or without user tracing), this information will be stored in our database during the course of the experiment. At the end of the main task the above information will be collected from the database and recorded into independent CSV files under the following folders and files structure:

1.	(folder in /var/www/html/binarytask-data-<magic-number>/)

	a.	Condition_Name (or ExcludedParticipants)

		i.	User_Details

			1.	MturkID_user_details.csv
  	
		ii.	User_ACC

			1.	participantID_user_acc.csv
  	
		iii.	IBL_Data

			1.	participantID_ibl_data.csv
  	
		iv.	User_Behavior

			1.	participantID_user_behavior_data.csv
  	

In these CSV files:

-participantID column is a unique identifier for each participant composed by 6 characters (letters and/or numbers)

-mturkID column is the MTurk ID supplied in the URL (eg. http:<server>:<portNumber>/<mturkid>)

-The timestamps are when the trial finished, and are typically in the local time of where the server is running.


The remainging columns are brieflly explained on our database models.

## Database


## A tour of the code
