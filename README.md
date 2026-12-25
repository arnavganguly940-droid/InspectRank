# InspectRank
### An ML-Powered, Capacity-Aware Food Safety Inspection Planning System

**From Predicting Inspection Risk to Optimizing Real-World Inspection Operations**

[Live Application](https://inspect-rank.vercel.app/) • [GitHub Repository](https://github.com/arnavganguly940-droid/InspectRank) • [API Health Check](https://inspectrank-api.onrender.com/health)

---

## 1. Overview

Food safety inspection agencies operate with limited inspectors, limited time, and thousands of food establishments that require periodic monitoring.

Traditional inspection scheduling approaches can struggle to prioritize establishments effectively. Inspecting every establishment with equal frequency is neither practical nor necessarily the most effective use of limited resources.

**InspectRank** is an end-to-end machine learning and decision-support application designed to address this problem.

It uses historical food inspection records to estimate the probability that an establishment will fail a future inspection. It then converts these predictions into an operational inspection plan by considering:

- Predicted inspection failure probability.
- Geographic distribution of establishments.
- Risk distribution across geographic zones.
- Daily inspection capacity.
- Inspector-to-zone assignments.

Rather than stopping at a machine learning prediction, InspectRank connects predictive analytics with resource allocation and operational decision-making.

The system combines a machine learning pipeline, a FastAPI backend, a MySQL database, and a React-based interactive dashboard.

---

## 2. Live Application

**Try InspectRank:**

https://inspect-rank.vercel.app/

**Backend API:**

https://inspectrank-api.onrender.com

**API Health Check:**

https://inspectrank-api.onrender.com/health

**Interactive API Documentation:**

https://inspectrank-api.onrender.com/docs

The application provides an interface for working with inspection predictions, establishment information, inspection planning, inspector assignments, and inspection history.

---

## 3. Problem Statement

Consider a city with thousands of food establishments but a limited number of available inspectors.

The agency must answer several questions:

1. Which establishments are more likely to fail their next inspection?
2. How should inspection priorities be determined?
3. How should inspections be distributed across geographic regions?
4. How can a fixed daily inspection capacity be used effectively?
5. How should inspectors be assigned to selected establishments?
6. How can actual inspection outcomes be stored and used as operational history?

A conventional classification model only addresses the first question.

InspectRank attempts to connect these stages into a single workflow.

### Project Objectives

- Predict the probability of an establishment failing a future inspection.
- Rank establishments according to predicted risk.
- Allocate a fixed number of inspections across geographic zones.
- Assign inspectors to the resulting inspection schedule.
- Maintain inspection and prediction records in a relational database.
- Provide an interactive interface for operational monitoring.

---

## 4. System Architecture

```text
              HISTORICAL INSPECTION DATA
                          |
                          v
                 DATA PREPROCESSING
                          |
                          v
                 FEATURE ENGINEERING
                          |
                          v
                  TRAINED ML PIPELINE
                          |
                          v
              FAILURE PROBABILITY SCORES
                          |
                          v
              ESTABLISHMENT RISK RANKING
                          |
                          v
             GEOGRAPHIC ZONE ALLOCATION
                          |
                          v
                INSPECTOR ASSIGNMENT
                          |
                          v
                  MYSQL DATABASE
                          |
                          v
                 FASTAPI BACKEND
                          |
                          v
                REACT WEB DASHBOARD
                          |
                          v
              ACTUAL INSPECTION RECORDS
```

The architecture separates machine learning, operational planning, database management, API services, and the user interface.

This makes the system easier to maintain and allows individual components to be improved independently.

---

## 5. Key Features

### 5.1 Machine Learning-Based Risk Prediction

The trained Random Forest pipeline estimates the probability of failure for each establishment.

Instead of producing only a binary Pass/Fail prediction, the system uses predicted probabilities to rank establishments according to their estimated inspection risk.

This provides a more flexible basis for prioritization.

### 5.2 Historical Feature Engineering

Historical inspection information is transformed into establishment-level predictive features.

The feature engineering pipeline considers information such as:

- Previous inspection outcomes.
- Historical failure patterns.
- Inspection frequency and recency.
- Violation-related information.
- Establishment risk category.
- Facility category.
- Geographic coordinates.
- Nearby establishment characteristics.
- Time-related patterns.

Spatial features are generated using the BallTree nearest-neighbour approach.

These features help represent both an establishment's inspection history and its surrounding geographical context.

### 5.3 Probability-Based Ranking

Each establishment receives a predicted failure probability.

The establishments are sorted in descending order of predicted probability, allowing the planning system to identify higher-priority candidates.

### 5.4 Capacity-Aware Inspection Planning

InspectRank incorporates operational constraints into the inspection selection process.

The current planning configuration uses:

| Parameter | Value |
|---|---:|
| Daily inspection capacity | 72 |
| Geographic zones | 12 |
| Minimum inspections per zone | 2 |
| Risk sample size per zone | 20 |

The planning algorithm works as follows:

1. Retrieve establishment-level predictions.
2. Associate establishments with geographic zones.
3. Calculate a risk score for each zone using the average predicted failure probability among its top 20 candidates.
4. Reserve a minimum of two inspections for every zone.
5. Distribute the remaining inspection slots proportionally to zone risk.
6. Use the largest-remainder method to distribute leftover slots.
7. Select the highest-risk establishments within each zone.
8. Rank the final inspection list by predicted failure probability.

The result is a fixed-capacity inspection plan designed to balance geographic coverage with predicted risk.

### 5.5 Inspector Assignment

After an inspection plan is generated, selected establishments are assigned to active inspectors based on their geographic zone.

The inspector dashboard provides information such as:

- Inspector identification.
- Assigned geographic zone.
- Daily inspection capacity.
- Number of assigned inspections.
- Remaining inspection capacity.
- Capacity status.

### 5.6 Inspection History Management

The system maintains historical inspection records in MySQL.

It distinguishes between:

- Imported historical inspections.
- Manually recorded inspections.

Users can record actual inspection outcomes through the application.

The backend validates establishment existence, inspection dates, allowed result values, and duplicate records before saving new entries.

### 5.7 Interactive Dashboard

The React frontend provides an interface for interacting with the inspection planning system.

It connects to the FastAPI backend and displays operational information retrieved from the database.

---

## 6. Machine Learning Pipeline

The predictive component is built using Python and Scikit-learn.

### Model

**Random Forest Classifier**

The model estimates the probability of an establishment failing a future inspection.

The prediction pipeline uses:

```python
probabilities = pipeline.predict_proba(X)[:, 1]
```

The resulting probabilities can be stored against establishment IDs and prediction dates.

### Why Probability-Based Prediction?

A binary classification output only indicates whether an establishment is predicted to pass or fail.

However, inspection planning requires prioritization.

For example, if three establishments receive predicted failure probabilities of:

- Establishment A: 0.84
- Establishment B: 0.67
- Establishment C: 0.29

The planning system can prioritize A over B and B over C.

These values are illustrative examples, not actual model predictions.

### Feature Engineering

The feature engineering process transforms historical inspection records into structured establishment-level features.

Important feature categories include:

| Category | Purpose |
|---|---|
| Inspection history | Represent previous inspection activity |
| Failure history | Capture historical failure patterns |
| Temporal features | Represent inspection timing and recency |
| Violation features | Capture violation-related information |
| Establishment features | Represent facility and risk categories |
| Spatial features | Represent geographical proximity and local context |

### Model Development

The model development experiments and analysis are documented in the Jupyter notebooks:

- `notebooks/1st-step.ipynb`
- `notebooks/2nd-step.ipynb`

These notebooks contain the project's machine learning development work.

---

## 7. Data

The project is based on publicly available food inspection information from the City of Chicago.

**Dataset:** Chicago Food Inspections

The dataset contains inspection records associated with food establishments, including inspection dates, inspection types, outcomes, and violation information.

The project uses historical inspection records to construct predictive features and train the classification pipeline.

### Database Snapshot

The deployed MySQL database contains the following data at the time of documentation:

| Data | Records |
|---|---:|
| Establishments | 26,827 |
| Imported inspection records | 133,409 |
| Manually recorded inspection records | 2 |

Imported inspection outcomes in the current database:

| Outcome | Records |
|---|---:|
| Pass | 103,222 |
| Fail | 30,187 |

These are database record counts, not model evaluation results.

The dataset is sourced from the City of Chicago's public data portal. The database represents the project's processed and stored data snapshot.

---

## 8. Database Design

MySQL is used as the persistent storage layer.

The application uses eight principal tables.

| Table | Responsibility |
|---|---|
| `establishments` | Stores establishment details and geographical information |
| `inspections` | Stores imported and manually recorded inspection history |
| `establishment_features` | Stores engineered features used for prediction |
| `establishment_regions` | Maps establishments to geographic zones |
| `predictions` | Stores predicted failure probabilities and model versions |
| `inspection_plans` | Stores inspection plan metadata |
| `inspection_plan_items` | Stores selected establishments and their priority rankings |
| `inspectors` | Stores inspector information and capacity |

### Database Workflow

```text
establishments + inspections
             |
             v
    Feature Engineering
             |
             v
  establishment_features
             |
             v
       ML Predictions
             |
             v
        predictions
             |
             v
      Inspection Plan
             |
             v
   inspection_plans
             |
             v
   inspection_plan_items
             |
             v
       Inspectors
```

This database structure separates source data, engineered features, predictions, planning decisions, and operational records.

---

## 9. Technology Stack

| Layer | Technologies |
|---|---|
| Programming Language | Python |
| Data Processing | Pandas, NumPy |
| Machine Learning | Scikit-learn |
| Spatial Processing | BallTree |
| Backend | FastAPI |
| API Server | Uvicorn |
| Database | MySQL |
| Database Integration | SQLAlchemy, PyMySQL |
| Frontend | React, JavaScript |
| Frontend Build Tool | Vite |
| Frontend Icons | Lucide React |
| Model Persistence | Joblib |
| Version Control | Git, GitHub |
| Backend Deployment | Render |
| Database Hosting | Railway |
| Frontend Deployment | Vercel |

---

## 10. Project Structure

```text
InspectRank/
│
├── backend/
│   ├── main.py
│   ├── database.py
│   └── services/
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── api.js
│   │   └── ...
│   ├── package.json
│   └── ...
│
├── models/
│   └── inspectrank_best_pipeline.joblib
│
├── notebooks/
│   ├── 1st-step.ipynb
│   └── 2nd-step.ipynb
│
├── .gitignore
└── requirements.txt
```

---

## 11. Backend API

The backend is implemented using FastAPI.

It provides the application with services for:

- Establishment information retrieval.
- Prediction operations.
- Inspection plan generation.
- Inspector assignment.
- Inspection history management.
- Health monitoring.

Interactive API documentation is available through FastAPI's Swagger interface:

https://inspectrank-api.onrender.com/docs

The Swagger interface provides access to the API routes and their request and response schemas.

---

## 12. Local Installation and Setup

### Prerequisites

Install the following:

- Python 3.10 or later.
- Node.js and npm.
- MySQL Server.
- Git.

### Step 1: Clone the Repository

```bash
git clone https://github.com/arnavganguly940-droid/InspectRank.git

cd InspectRank
```

### Step 2: Create a Python Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### Step 3: Install Python Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

Create a `.env` file in the project root directory.

Example:

```env
DB_HOST=localhost
DB_PORT=3307
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=inspectrank

FRONTEND_URL=http://localhost:5173
```

Replace the example credentials with your own MySQL configuration.

**Important:** Never commit your `.env` file or expose database credentials publicly.

### Step 5: Configure the Database

Create a MySQL database named:

```sql
CREATE DATABASE inspectrank;
```

Import the project's database schema and data into the database before starting the application.

The application expects the tables described in the Database Design section.

### Step 6: Start the Backend

From the project root:

```bash
uvicorn backend.main:app --reload --port 8000
```

The backend will be available at:

```text
http://localhost:8000
```

Swagger documentation:

```text
http://localhost:8000/docs
```

### Step 7: Start the Frontend

Open a second terminal:

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Create a frontend `.env` file:

```env
VITE_API_URL=http://localhost:8000
```

Start the development server:

```bash
npm run dev
```

The frontend will be available at:

```text
http://localhost:5173
```

---

## 13. Deployment Architecture

InspectRank is deployed using a cloud-based architecture.

| Component | Hosting Platform |
|---|---|
| React Frontend | Vercel |
| FastAPI Backend | Render |
| MySQL Database | Railway |
| Source Code | GitHub |

### Deployment Flow

```text
              USER
               |
               v
        VERCEL FRONTEND
               |
               v
         FASTAPI BACKEND
             RENDER
               |
               v
        RAILWAY MYSQL
```

The frontend communicates with the backend through the configured `VITE_API_URL`.

The backend connects to Railway MySQL through environment-based database credentials.

CORS is configured to allow communication between the deployed frontend and backend.

Sensitive configuration values are maintained as deployment environment variables rather than being committed to the repository.

---

## 14. Engineering Decisions

Several design decisions connect machine learning predictions with practical inspection operations.

**1. Predictive probabilities instead of only binary labels**

The system uses probability estimates to support ranking and prioritization rather than relying exclusively on Pass/Fail classifications.

**2. Separate prediction and planning layers**

The ML pipeline estimates establishment-level risk. A separate planning module converts these estimates into an inspection schedule.

**3. Geographic allocation**

Risk-based selection is performed within geographic zones instead of simply selecting the globally highest-risk establishments.

**4. Explicit capacity constraints**

The planning algorithm works with a fixed daily capacity and minimum geographic coverage requirements.

**5. Relational database persistence**

Predictions, inspection history, planning decisions, and inspector assignments are stored in separate relational tables.

**6. Separation of frontend and backend**

React handles the user interface, while FastAPI handles prediction-related operations, planning, validation, and database interaction.

---

## 15. Limitations and Future Improvements

InspectRank is a prototype decision-support system. It is not intended to replace professional food safety inspectors or regulatory judgment.

Potential improvements include:

- More extensive model calibration and evaluation.
- Testing across different time periods and geographic regions.
- Monitoring changes in prediction performance over time.
- Incorporating travel distance and estimated inspection duration into scheduling.
- More advanced inspector routing and workload balancing.
- Automated model retraining as new inspection outcomes become available.
- Improved model explainability using feature importance and SHAP.
- Role-based access control for operational users.
- Automated testing and continuous integration.
- Better monitoring of API performance and database operations.

A particularly valuable future direction is to compare predicted risk against actual inspection outcomes over time and use those results to evaluate the practical effectiveness of inspection allocation.

---

## 16. Disclaimer

InspectRank is an educational and portfolio project developed to demonstrate the application of machine learning, data engineering, backend development, database design, and resource allocation to a public-sector operational problem.

Predicted failure probabilities are estimates generated by a machine learning model. They do not establish that an establishment has violated food safety regulations.

Final inspection decisions should remain subject to qualified human judgment and applicable regulatory procedures.

---

## 17. Author

**Developed by: Arnav Ganguly**

Student, Environmental Science and Engineering  
Indian Institute of Technology Bombay

Interested in Machine Learning, Data Science, Applied AI, and building data-driven systems for real-world problems.

---

**InspectRank — Turning Predictive Insights into Operational Decisions.**
