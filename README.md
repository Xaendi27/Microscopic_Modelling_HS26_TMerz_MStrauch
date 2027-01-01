# Microscopic_Modelling_HS26_TMerz_MStrauch

Project for the course *Microscopic Modelling and Simulation of Traffic Operations* (HS2026) by Timon Merz and Marc Strauch.

## Introduction

Congestion occurs frequently at the on- and off-ramps of the A13 highway in Landquart and spills back onto the highway which in turn causes traffic to deviate from the highway and congest the infrastructure of the villages. Using a microscopic traffic simulation in SUMO, this project examines whether operational traffic management measures can improve the situation during the evening peak (16:00-19:00).

## Scenarios

| Folder | Scenario | TraCI |
|---|---|---|
| `scenario_1` | Peak hour demand with the current road layout (Baseline) | no |
| `scenario_2` | Metering signal on the western entry of the roundabout | yes |
| `scenario_3` | Emergency lane used as an additional lane before both Landquart off-ramps | no |
| `scenario_4` | Combination of scenarios 2 and 3 | yes |

## Requirements

- SUMO 1.27.1, with the environment variable `SUMO_HOME` set
- Python 3 with the following packages:

```powershell
pip install sumolib traci libsumo pandas numpy matplotlib jupyter
```

## Project structure

```text
project-root/
├── README.md
├── demand_model_data/
│   └── researched_data/
│       ├── vehicle_type_distribution/
│       └── demand_data/
├── simulation_models/
│   ├── scenario_1_model_base/
│   │   ├── Configuration.sumocfg
│   │   ├── Network.net.xml
│   │   ├── Demand.xml                  #split up between LW (heavy traffic) and PW (passenger traffic)
│   │   ├── RunSimulation.py
│   │   └── AdditionalFiles.xml
│   ├── scenario_2_model/
│   │   ├── Configuration.sumocfg
│   │   ├── Network.net.xml
│   │   ├── Demand.xml                  #split up between LW (heavy traffic) and PW (passenger traffic)
│   │   ├── RunSimulation.py
│   │   └── AdditionalFiles.xml
│   ├── scenario_3_model/
│   │   ├── Configuration.sumocfg
│   │   ├── Network.net.xml
│   │   ├── Demand.xml                  #split up between LW (heavy traffic) and PW (passenger traffic)
│   │   ├── RunSimulation.py
│   │   └── AdditionalFiles.xml
│   ├── scenario_4_model/
│   │   ├── Configuration.sumocfg
│   │   ├── Network.net.xml
│   │   ├── Demand.xml                  #split up between LW (heavy traffic) and PW (passenger traffic)
│   │   ├── RunSimulation.py
│   │   └── AdditionalFiles.xml
│   └── RunAllSimulations.py
├── simulation_output/                  #for describtion of the outputs see Section Outputs
│   ├── scenario_1/
│   ├── scenario_2/
│   ├── scenario_3/
│   └── scenario_4/
└── simulation_analysis/
    └── scenario_analysis.ipynb

**Note on the demand files:** The files in `demand_model_data/researched_data/` contain the general demand data. Each scenario has its own `Demand.xml` because the routes have to match the changes made to its network.
```

## Running the simulations

All commands are run in PowerShell from the project root.

A single scenario:

```powershell
python simulation_models\scenario_1_model_base\RunSimulation.py
python simulation_models\scenario_2_model\RunSimulation.py
python simulation_models\scenario_3_model\RunSimulation.py
python simulation_models\scenario_4_model\RunSimulation.py
```

All scenarios without the graphical interface (only getting the results):

```powershell
python simulation_models\RunAllSimulations.py
```

Scenarios 2 and 4 must be started through their Python script. Opening the configuration file directly in SUMO runs them without the metering control. (Is also possible)

Each scenario simulates 11,700 s (three hours plus 15 minutes run-out) with a time step of 0.5 s and random seed 42.

## Outputs

The results are written to `simulation_output/scenario_<n>/`. The file names start with a prefix that identifies the run, for example `s1_` or `s2_onoff_42_`.

| File | Content |
|---|---|
| `edgedata_15min.xml`, `edgedata_1h.xml` | Speed, density, time loss and volumes per edge per interval (15min/1h) |
| `tripinfo.xml` | Travel time, time loss and waiting time per vehicle |
| `summary.xml` | Network state over time |
| `statistics.xml` | Inserted, running and waiting vehicles, trip statistics |
| `control.csv` | Scenarios 2 and 4 only: queues, inflows and red time of the metering signal, per minute |

## Analysis of the outputs

The outputs are analysed in `simulation_analysis/scenario_analysis.ipynb`. Run the simulations first, then open the notebook and select *Restart & Run All*.

The notebook

- reads the XML files with `xml.etree.ElementTree`, the `control.csv` files with `pandas` and the networks with `sumolib`,
- computes the key performance indicators
- estimates the queues on the approaches to the roundabout as the number of vehicles on edges where the 15-minute mean speed is below 50 % of the speed limit,
- plots the cumulative inflow, network mean density and speed, speed on the A13 over space and time, and fundamental diagrams at the off-ramps.

Figures and tables are saved in `simulation_analysis/figures/`.

## Data sources

- Demand: [National Passenger Transport Model (NPVM)](https://data.geo.admin.ch/browser/index.html#/collections/ch.are.belastung-personenverkehr-strasse), Federal Office for Spatial Development ARE
- Time-of-day profile: [ARE peak hour models](https://www.are.admin.ch/dam/fr/sd-web/zPiSX1BY12DK/VM_UVEK_Zeitscheiben_Spitzenstundenmodelle_Bericht_20161101.pdf)
- Motorway counts: [Swiss Automatic Road Traffic Counting (SASVZ)](https://www.astra.admin.ch/de/schweizerische-automatische-strassenverkehrszaehlung-sasvz), Federal Roads Office ASTRA
- Network: [OpenStreetMap](https://www.openstreetmap.org/export#map=13/46.95636/9.55965)
