# Microscopic_Modelling_HS26_TMerz_MStrauch

## Project structure

```text
project-root/
├── README.md
├── demand_model_data/
│   └── researched_data/
│       ├── vehicle_type_distribution/
│       └── demand_data/
├── simulation_models/
│   ├── scenario_1_model/
│   │   ├── Configuration.sumocfg
│   │   ├── Network.net.xml
│   │   ├── Demand.xml
│   │   ├── RunSimulation.py
│   │   └── AdditionalFiles.xml
│   ├── scenario_2_model/
│   │   ├── Configuration.sumocfg
│   │   ├── Network.net.xml
│   │   ├── Demand.xml
│   │   ├── RunSimulation.py
│   │   └── AdditionalFiles.xml
│   └── scenario_3_model/
│       ├── Configuration.sumocfg
│       ├── Network.net.xml
│       ├── Demand.xml
│       ├── RunSimulation.py
│       └── AdditionalFiles.xml
├── simulation_output/
└── simulation_analysis/
```


python s2_metering_run.py --mode none --gui     # ohne Metering, Ampel immer grün
python s2_metering_run.py --mode onoff --gui    # mit Metering