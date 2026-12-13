# ✈️ AeroOps AI

### AI-Powered Airport Operations, Traffic Forecasting & Disruption Recovery

**Predict. Simulate. Optimise. Recover.**

## 1. Project Overview

AeroOps AI is an intelligent airport operations decision-support system developed to explore how data science, machine learning and simulation can improve airport operational efficiency.

Using a major European airport as a case study, the project combines historical flight data, real-world airport geometry, traffic forecasting, Monte Carlo simulation and runway scheduling optimisation within an interactive 3D environment.

The system demonstrates how data-driven decision-making can support airport disruption management, reduce simulated delays and minimise potential economic losses.

## 2. Key Features

- **Flight Traffic Forecasting:** Predict hourly aircraft movements using machine learning.
- **Interactive 3D Airport Simulator:** Visualise aircraft movements, runways, taxiways and parking stands.
- **Disruption Simulation:** Evaluate the impact of runway closures lasting 30, 60 and 90 minutes.
- **Monte Carlo Risk Analysis:** Estimate operational delays under different disruption scenarios.
- **Intelligent Recovery Optimisation:** Reschedule aircraft movements using a greedy earliest-available scheduling algorithm.
- **Economic Impact Assessment:** Estimate potential financial savings associated with delay reduction.
- **Airline Realism:** Airline-themed aircraft colours, tail badges, labels, windows and landing gear.
- **Operational Dashboard:** Monitor forecasting performance, disruption scenarios and recovery outcomes.

## 3. Data Sources

| Source | Purpose |
|---|---|
| Open Performance Data Initiative (OPDI) | Historical flight movement data |
| OpenStreetMap (OSM) | Airport infrastructure and spatial geometry |
| EUROCONTROL | Aviation statistics and operational context |
| IATA | Economic context of aviation delays |

### Dataset Overview

| Metric | Value |
|---|---:|
| Raw flight records | 1,036,088 |
| Airport flight movements | 12,735 |
| Departures | 6,232 |
| Arrivals | 6,503 |
| Airport geometry elements | 507 |
| Observation period | January 2025 |

## 4. System Architecture

```text
Historical Flight Data       OpenStreetMap
          │                       │
          ▼                       ▼
     Data Ingestion        Airport Geometry
          │                       │
          ▼                       │
      Bronze Layer                │
          │                       │
          ▼                       │
      Silver Layer                │
          │                       │
          ▼                       │
       Gold Layer                 │
          │                       │
          ▼                       │
  Feature Engineering             │
          │                       │
          ▼                       │
   ML Traffic Forecasting         │
          │                       │
          ▼                       │
   Monte Carlo Simulation         │
          │                       │
          ▼                       │
    Recovery Optimisation         │
          │                       │
          ▼                       ▼
       Dashboard & 3D Airport Simulator
```

The project follows a Medallion Architecture to separate raw data, cleaned datasets and analytical outputs.

## 5. Technology Stack

| Technology | Application |
|---|---|
| Python | Data processing, simulation and optimisation |
| DuckDB | Analytical database and Parquet queries |
| Pandas & NumPy | Data transformation and numerical analysis |
| Scikit-learn | Machine learning |
| Streamlit | Interactive analytical dashboard |
| HTML, CSS & JavaScript | Interactive airport simulator |
| OpenStreetMap | Geospatial airport infrastructure |
| Git & GitHub | Version control and collaboration |

## 6. Machine Learning

Multiple forecasting models and statistical baselines were evaluated to predict hourly aircraft movements.

| Model | Validation MAE |
|---|---:|
| **Random Forest** | **2.7190** |
| Historical Average | 2.9256 |
| Gradient Boosting | 3.0093 |
| Weekly Naive | 3.1250 |
| Linear Regression | 3.1734 |
| Daily Naive | 3.9028 |

Random Forest achieved the lowest mean absolute error during validation.

The most influential predictive feature was the number of aircraft movements recorded during the corresponding hour of the previous day.

These results represent validation performance and should not be interpreted as guaranteed performance on unseen operational data.

## 7. Disruption Simulation

The Monte Carlo simulation evaluates the operational consequences of temporary runway unavailability.

| Runway Closure | Mean Simulated Delay |
|---|---:|
| 30 minutes | 1,181.4 minutes |
| 60 minutes | 2,513.1 minutes |
| 90 minutes | 3,890.8 minutes |

The results demonstrate how temporary infrastructure disruptions can generate cascading delays throughout an airport's operational schedule.

## 8. Recovery Optimisation Results

The recovery engine was evaluated across 30 simulated disruption scenarios.

| Performance Indicator | Result |
|---|---:|
| Successful recovery scenarios | 30/30 |
| Baseline cumulative delay | 72,780 minutes |
| Optimised cumulative delay | 44,969 minutes |
| **Total delay saved** | **27,811 minutes** |
| **Simulated delay reduction** | **38.21%** |
| **Illustrative economic savings** | **€3,615,430** |

Economic savings are calculated using an illustrative delay cost of €130 per minute.

These results are relative to the implemented simulation baseline. They represent experimental outcomes rather than verified real-world airport savings.

## 9. Interactive 3D Airport Simulator

The airport simulator provides a visual representation of aircraft movements within the airport environment.

### Airline Realism Update

The latest simulator update introduces:

- Consistent runway 25/07 directional flow.
- Aircraft orientation aligned with ground and flight trajectories.
- Improved aircraft positioning at parking stands.
- Airline-themed aircraft liveries.
- Airline identification labels and tail badges.
- Aircraft windows and landing gear.
- Flight metadata integration when exported JSON data is available.
- Airport infrastructure based on OpenStreetMap geometry.

The simulator combines real-world airport geometry and available historical flight metadata with synthetic aircraft movement trajectories.

Airline liveries are simplified artistic representations and are not exact reproductions of official airline branding.

## 10. Installation and Setup

### Prerequisites

- Python 3
- Git
- VS Code or another development environment
- Modern web browser

### Step 1 — Clone the Repository

```bash
git clone <repository-url>
cd AeroOps-AI
```

### Step 2 — Create a Virtual Environment

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Activate on Linux or macOS:

```bash
source .venv/bin/activate
```

### Step 3 — Install Dependencies

If the repository contains a requirements file:

```bash
pip install -r requirements.txt
```

### Step 4 — Export Flight Data

From the project root, execute:

```bash
python src/export_simulation_flights.py
```

This prepares the flight metadata required by the frontend simulator.

### Step 5 — Launch the Airport Simulator

```bash
python -m http.server 8000
```

Open the following address in your browser:

```text
http://localhost:8000/frontend/ber_simulator.html
```

Press `Ctrl + Shift + R` to reload the latest frontend assets.

### Updating an Existing Installation

To install the Airline Realism Update, replace only:

```text
frontend/ber_simulator.html
```

Preserve the existing `data/` directory and all other project files. Regenerate the flight export and restart the local server if necessary.

## 11. Scientific Limitations

- Historical flight data does not contain sufficient scheduled movement timestamps for genuine flight delay prediction.
- Passenger-level and ground-handling information is unavailable.
- Data coverage for 26–27 January 2025 is incomplete.
- Aircraft trajectories and runway disruption scenarios are simulated.
- The recovery algorithm does not incorporate every real-world air traffic control constraint.
- Economic savings depend on assumed delay costs.
- The system has not been validated in a live airport operational environment.

AeroOps AI is a research prototype and decision-support demonstrator, not a certified air traffic control or aircraft navigation system.

## 12. Future Development

- Real-time aviation data integration.
- Weather-aware traffic forecasting.
- Multi-agent AI for operational coordination.
- Intelligent runway and gate allocation.
- Passenger connection and waiting-time analysis.
- Reinforcement learning for disruption recovery.
- Advanced aircraft separation and safety constraints.
- Natural language airport operations assistant.
- Automated operational risk reporting.
- Cloud deployment and MLOps integration.

## 13. Acknowledgements

- Open Performance Data Initiative
- OpenStreetMap contributors
- EUROCONTROL
- International Air Transport Association

---

**AeroOps AI — Turning Aviation Data into Intelligent Operational Decisions.**
