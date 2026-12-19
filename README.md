# Statistical Analysis — Binary Task with Observability of Change

This branch contains the R scripts and data required to reproduce the statistical analyses and results reported in the manuscript *Memory, Learning, and Selective Support in Experience-Based Choice*, submitted to the *Journal of Experimental Psychology: Learning, Memory, and Cognition (JEP:LMC)*.
The project includes the data preparation procedures, statistical analyses, visualizations, and model comparisons for both experiments. All analyses are implemented in **R** and organized to facilitate reproducibility.

---

# Project Organization

The project is organized into two main folders:

## Folder: `Data`

Contains the CSV files required to reproduce the analyses of both experiments. These files include participant-level information, behavioral data, IBL model outputs, model-fitting results, intervention data, and questionnaire responses.

The data files are organized as follows:

### Study 1

- `all_UserDetails_S1.csv` – Participant-level information.
- `all_UserData_S1.csv` – Behavioral data.
- `all_IBLData_S1.csv` – IBL model outputs.
- `all_FittingData_S1.csv` – Model-fitting results.
- `Questionnaire/IntroData_Experiment1.csv` – Introductory questionnaire data.
- `Questionnaire/QuestionnaireExp1.csv` – Questionnaire responses.
- `Exp1_ExtraModels_Results/WinStayLoseShift_data_S1.csv` – Win-Stay-Lose-Shift model results.
- `Exp1_ExtraModels_Results/KalmanFilter_data_S1.csv` – Kalman Filter model results.

### Study 2

- `all_UserDetails_S2.csv` – Participant-level information.
- `all_UserData_S2.csv` – Behavioral data.
- `all_IBLData_S2.csv` – IBL model outputs.
- `all_IBLData_P1_S2.csv` – IBL model outputs for Phase 1.
- `all_IBLData_BestDecay_P1_S2.csv` – IBL model outputs using the best-fitting decay for Phase 1.
- `all_IBLData_Fixed_P1_S2.csv` – IBL model outputs using a fixed decay for Phase 1.
- `all_FittingData_S2.csv` – Model-fitting results.
- `all_InterventionData_S2.csv` – Intervention data.
- `Questionnaire/IntroData_Experiment2.csv` – Introductory questionnaire data.
- `Questionnaire/QuestionnaireExp2.csv` – Questionnaire responses.


### Additional Files:

### Additional Files

The `Data/` folder also contains the subfolders `Experiment1_OriginalFiles/` and `Experiment2_OriginalFiles/`, which store the original data files from both experiments. These files are retained for reference and completeness but are not directly used by the current analysis scripts.

## Folder: `Scripts`

Contains the R and R Markdown files responsible for data preparation, statistical analyses, model comparisons, and report generation. The scripts are organized to support both independent execution of each study and automatic reproduction of the complete analysis pipeline.

The folder contains the following files:

- `Functions_Libraries.R` – Loads the required R packages and defines common functions used throughout the analyses.
- `LoadCleanDataExp1.Rmd` – Loads, cleans, and prepares the data required for the Study 1 analyses.
- `Analysis_Study1.Rmd` – Performs the statistical analyses and model comparisons for Study 1, generating the corresponding figures and tables.
- `LoadCleanDataExp2.Rmd` – Loads, cleans, and prepares the data required for the Study 2 analyses.
- `Analysis_Study2.Rmd` – Performs the statistical analyses and model comparisons for Study 2, generating the corresponding figures and tables.
- `Report_JEP_LMC.Rmd` – Coordinates the analysis workflow and generates the complete report containing the results from both studies.
- `references.bib` – Contains the bibliographic references used in the final report.

---

# Reproducing the Analyses

This section describes the requirements, project setup, and procedures for reproducing the analyses reported in the paper.

## Prerequisites

The following software is required:
- **R** (a recent version is recommended)
- **RStudio**
- All required R packages must be installed before running the analyses. The scripts load the required packages during execution.

---

## Project Setup

To prepare the project for running the analyses:

1. Clone or download this repository branch.
2. Open the downloaded repository folder in RStudio.
3. Create a new R Project in the repository folder, if one does not already exist.
4. Set the repository folder as the working directory to ensure that the scripts can locate the `Data/` and `Scripts/` folders correctly.

Once the project is set up, you can proceed to the analysis instructions below.


## Running the Analyses

### Recommended: Run the Full Analysis Automatically

The recommended approach is to execute the complete analysis through a single R Markdown document.

**File:** `Scripts/Report_JEP_LMC.Rmd`

To reproduce all analyses and generate the report:

1. Open `Scripts/Report_JEP_LMC.Rmd` in RStudio.
2. Knit the document to PDF or HTML.

This document automatically calls the required scripts in the correct order and generates a comprehensive report containing the analyses, figures, and tables reported in the paper.

An example of the generated output is provided as:

- `Report_JEP_LMC.pdf`

---

### Alternative: Run Scripts Individually

Alternatively, each study can be reproduced independently by executing its corresponding scripts.

**IMPORTANT NOTE:** When running scripts individually, make sure that the libraries and common functions defined in `Functions_Libraries.R` are loaded before executing the analyses. This setup code is included at the beginning of each analysis script.
---

#### Study 1

**1. Load and Clean Data**

**File:** `Scripts/LoadCleanDataExp1.Rmd`

This script:

- Loads all data files related to Study 1 from the `Data/` folder.
- Removes incomplete or duplicate participant records.
- Prepares the data for subsequent statistical analyses.

**Required data files** (located in `Data/`):

- `all_UserDetails_S1.csv`
- `all_UserData_S1.csv`
- `all_IBLData_S1.csv`
- `all_FittingData_S1.csv`
- `Questionnaire/IntroData_Experiment1.csv`
- `Questionnaire/QuestionnaireExp1.csv`
- `Exp1_ExtraModels_Results/WinStayLoseShift_data_S1.csv`
- `Exp1_ExtraModels_Results/KalmanFilter_data_S1.csv`


**2. Run Analyses**

**File:** `Scripts/Analysis_Study1.Rmd`

This script reproduces the statistical analyses, figures, and tables reported in the paper for Study 1.

---

#### Study 2

3. Load and Clean Data

**File:** `Scripts/LoadCleanDataExp2.Rmd`

This script:

- Loads all data files related to Study 2 from the `Data/` folder.
- Removes incomplete or duplicate participant records.
- Prepares the data for subsequent statistical analyses.

**Required data files** (located in `Data/`):

- `all_UserDetails_S2.csv`
- `all_UserData_S2.csv`
- `all_IBLData_S2.csv`
- `all_IBLData_P1_S2.csv`
- `all_IBLData_BestDecay_P1_S2.csv`
- `all_IBLData_Fixed_P1_S2.csv`
- `all_FittingData_S2.csv`
- `all_InterventionData_S2.csv`
- `Questionnaire/IntroData_Experiment2.csv`
- `Questionnaire/QuestionnaireExp2.csv`

4. Run Analyses

**File:** `Scripts/Analysis_Study2.Rmd`

This script reproduces the statistical analyses, figures, and tables reported in the paper for Study 2.

---

#### Both Studies: Final Report

5. Generate the Paper Report

**File:** `Scripts/Report_JEP_LMC.Rmd`

This script:

- Uses the outputs generated by the previous scripts.
- Produces descriptive statistics, plots, statistical tests, and correlations.
- Combines the results from both studies into a comprehensive report.
- Generates the final report used to support the results presented in the paper.

---

# Output Folders

The folders `Plots_Exp1` and `Plots_Exp2` are created automatically when the corresponding analysis scripts are executed.

These folders contain all figures generated during the analyses, including those reported in the paper and additional figures used for supplementary analyses and model comparisons.

No manual folder creation or additional setup is required.

---

# Reproducibility

The analysis pipeline is designed to reproduce the statistical results, figures, and tables reported in the paper using the provided data and scripts.

For convenience, the recommended approach is to execute `Report_JEP_LMC.Rmd`, which coordinates the analysis workflow and generates the complete report.
