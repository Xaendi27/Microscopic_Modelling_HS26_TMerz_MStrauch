import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SCENARIOS = [
    ROOT / "scenario_1_model_base" / "RunSimulation.py",
    ROOT / "scenario_2_model" / "RunSimulation.py",
    ROOT / "scenario_3_model" / "RunSimulation.py",
    ROOT / "scenario_4_model" / "RunSimulation.py",
]

if __name__ == "__main__":
    for script in SCENARIOS:
        if not script.exists():
            print(f"FEHLT: {script}")
            sys.exit(1)
        print(f"Starte {script.parent.name} ...")
        subprocess.run([sys.executable, str(script), "--nogui"], cwd=script.parent, check=True)
    print("Alle Szenarien sind durchgelaufen.")