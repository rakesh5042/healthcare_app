# Healthcare Patient Journey Analyser

A desktop data analysis application built with **Python** and **Tkinter** for the MSDS 5033 Python Group Assignment. The app loads, cleans, analyses, and visualises a real-world healthcare dataset of 3,000 patient records — all within a clean, modern GUI.

![App Screenshot](https://github.com/rakesh5042/healthcare_app/blob/main/Screenshot%202026-06-10%20013315.png?raw=true)

---

## Overview

This application analyses the **Healthcare Patient Journey** dataset (3,000 patients, 15 variables, 5 departments) and provides:

- **Dashboard** — KPI cards and live charts summarising the dataset at a glance
- **Analysis** — 5 in-depth tabbed tables covering cost, readmission, satisfaction, chronic conditions, and length of stay
- **Visualizations** — 4 embedded matplotlib charts (bar charts, box plots, comparison panels)
- **Report** — auto-generated text summary with a one-click "Save as .txt" export

---

## Features

| Page | What it shows |
|------|----------------|
| **Dashboard** | Total patients, avg age, avg cost, chronic condition %, complication rate, referred-out %, plus 3 live charts |
| **Analysis** | Cost by department, readmission by age group, satisfaction vs wait time, chronic condition impact, length of stay & procedures |
| **Visualizations** | Cost analysis, readmission rates, satisfaction & wait time box plot, chronic vs non-chronic comparison |
| **Report** | Auto-generated 7-section summary report with key findings and recommendations |

---

## Tech Stack

- Python 3.11
- Tkinter — GUI framework
- pandas & numpy — data cleaning and analysis
- matplotlib & seaborn — data visualisation
- Embedded charts via `FigureCanvasTkAgg`

---

## Getting Started

### 1. Install dependencies
```bash
pip install pandas numpy matplotlib seaborn
```

### 2. Download the dataset
The dataset is included in this repository as `healthcare_patient_journey.csv`.

### 3. Update the dataset path
Open `healthcare_app.py` and set `DATASET_PATH` to the location of the CSV file on your machine:
```python
DATASET_PATH = r"healthcare_patient_journey.csv"
```

### 4. Run the application
```bash
python healthcare_app.py
```

> If the dataset isn't found at the configured path, the app shows a **Browse** button to locate it manually.

---

## Dataset

`healthcare_patient_journey.csv` contains 3,000 patient records with the following key fields:

- **Numerical**: `age`, `wait_time_min`, `length_of_stay_days`, `procedures_count`, `medication_count`, `total_cost`, `satisfaction_score`
- **Categorical**: `gender`, `admission_type`, `department`, `discharge_status`
- **Binary flags**: `chronic_condition`, `complications`, `readmitted_30d`

---

## Key Findings

- Patients with chronic conditions cost €1,213 more on average to treat
- The 61–75 age group has the highest 30-day readmission rate (25.9%)
- Wait time is negatively correlated with satisfaction (r = -0.31)
- Cardiology is the most expensive department; Neurology has the highest complication rate

---

## Project

Developed as part of **MSDS 5033 — Python Data Analysis & Application Development**.
