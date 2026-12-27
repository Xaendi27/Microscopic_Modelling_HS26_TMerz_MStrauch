import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CFG = HERE / "Configuration.sumocfg"

SUMO_HOME = os.environ.get("SUMO_HOME", r"C:\Program Files (x86)\Eclipse\Sumo")
SUMO = os.path.join(SUMO_HOME, "bin", "sumo.exe")
SUMO_GUI = os.path.join(SUMO_HOME, "bin", "sumo-gui.exe")

if __name__ == "__main__":
    if "--nogui" in sys.argv:
        cmd = [SUMO, "-c", str(CFG)]
    else:
        cmd = [SUMO_GUI, "-c", str(CFG)]
    subprocess.run(cmd, cwd=HERE, check=True)