"""Schritt 2: Szenario 2 simulieren. Basiert auf alinea.py aus der Vorlesung.

Gemessen wird der Rueckstau auf der Sued-Zufahrt, gesteuert die Ampel im Westen.
  --mode none    Ampel immer gruen (Referenz, gleiches Netz)
  --mode onoff   Rot bei langem Rueckstau im Sueden
  --mode alinea  ALINEA-Regelgesetz, Regelgroesse = Rueckstau Sued statt Belegung

Aus dem Projektordner aufrufen:  & $py s2_metering_run.py --mode onoff --gui
"""

import argparse
import csv
import os
import sys
from pathlib import Path

if "SUMO_HOME" in os.environ:
    sys.path.append(str(Path(os.environ["SUMO_HOME"]) / "tools"))
if "--gui" in sys.argv:
    import traci
else:
    try:
        import libsumo as traci  # gleiche Befehle, viel schneller, aber ohne GUI
    except ImportError:
        import traci
from sumolib import checkBinary

# ------------------------------------------------------------------ ANPASSEN
CFG = Path(__file__).resolve().parent / "metering" / "Configuration.sumocfg"
OUT = Path(__file__).resolve().parents[2] / "simulation_output" / "scenario_2"
TLS_ID = "METER_W"
WEST_EDGE = "177098115"  # wie in s2_metering_prepare.py
SOUTH_EDGES = [
    "177098124",
    "1159467908",
    "1159467907",
]  # Sued-Zufahrt, vom Kreisel aus rueckwaerts (evtl. mehrere)
WEST_QUEUE_EDGES = [WEST_EDGE]  # Stauraum West, vom Kreisel aus rueckwaerts
WEST_QUEUE_MAX = 11  # Fz; darueber wird das Metering ausgesetzt

YELLOW = 3.0  # s
QUEUE_SPEED = 10 / 3.6  # m/s, darunter gilt ein Fahrzeug als im Rueckstau
# onoff
Q_ON, Q_OFF = 6, 2  # Fz Rueckstau Sued: Rot anfordern / Rot beenden
RED_MIN, RED_MAX = 10.0, 25.0  # s
GREEN_MIN = 20.0  # s
# alinea
CYCLE = 45.0  # s
Q_TARGET = 4.0  # Fz, Sollwert Rueckstau Sued
K_R = 20.0  # (Fz/h) pro Fz
SATURATION_FLOW = 1250.0  # Fz/h Gruen und Spur, im eigenen Modell messen
MIN_RATE, MAX_RATE = 400.0, 1250.0  # Fz/h und Spur
# --------------------------------------------------------------------------


def queued(edges):
    """Fahrzeuge unter 10 km/h (zaehlt auch langsam nachrueckende, anders als HaltingNumber)."""
    return sum(
        traci.vehicle.getSpeed(v) < QUEUE_SPEED
        for e in edges
        for v in traci.edge.getLastStepVehicleIDs(e)
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["none", "onoff", "alinea"], default="onoff")
    p.add_argument("--gui", action="store_true")
    p.add_argument("--seed", default="42")
    a = p.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    tag = f"s2_{a.mode}_{a.seed}_"

    traci.start(
        [
            checkBinary("sumo-gui" if a.gui else "sumo"),
            "-c",
            str(CFG),
            "--seed",
            a.seed,
            "--output-prefix",
            tag,
            "--no-step-log",
            "true",
            "--tripinfo-output",
            str((OUT / "tripinfo.xml").resolve()),
            "--tripinfo-output.write-unfinished",
            "true",
            "--statistic-output",
            str((OUT / "statistics.xml").resolve()),
            "--duration-log.statistics",
            "true",
        ]
        + (["--start", "--quit-on-end"] if a.gui else [])
    )
    dt = traci.simulation.getDeltaT()
    end = traci.simulation.getEndTime()
    n_links = len(traci.trafficlight.getRedYellowGreenState(TLS_ID))

    state, since = "G", 0.0  # aktueller Signalzustand und seine Dauer
    rate, cycle_t, q_sum, green = MAX_RATE, 0.0, 0.0, CYCLE
    red_total, qs_min, qw_min = 0.0, 0, 0
    per_min = round(60 / dt)
    # Durchfluss an der Einfahrt = Fahrzeuge, welche die letzte Zufahrtskante verlassen
    prev = {"S": set(), "W": set()}
    west_last = WEST_EDGE + "_meter"
    flow = {"S": 0, "W": 0}

    with open(OUT / f"{tag}control.csv", "w", newline="") as f:
        log = csv.writer(f)
        log.writerow(
            [
                "time_s",
                "queue_south_veh",
                "queue_west_veh",
                "flow_south_veh",
                "flow_west_veh",
                "rate_veh_h",
                "red_s_total",
            ]
        )
        traci.trafficlight.setRedYellowGreenState(TLS_ID, "G" * n_links)
        while (
            traci.simulation.getTime() < end
            and traci.simulation.getMinExpectedNumber() > 0
        ):
            traci.simulationStep()
            t = traci.simulation.getTime()
            q_s, q_w = queued(SOUTH_EDGES), queued(WEST_QUEUE_EDGES)
            qs_min, qw_min = qs_min + q_s, qw_min + q_w
            override = q_w >= WEST_QUEUE_MAX
            since += dt
            new = state

            if a.mode == "onoff":
                if state == "G" and since >= GREEN_MIN and q_s >= Q_ON and not override:
                    new = "y"
                elif state == "y" and since >= YELLOW:
                    new = "r"
                elif (
                    state == "r"
                    and since >= RED_MIN
                    and (q_s <= Q_OFF or since >= RED_MAX or override)
                ):
                    new = "G"
            elif a.mode == "alinea":
                q_sum += q_s * dt
                cycle_t += dt
                if cycle_t >= CYCLE:
                    # ALINEA: r(k+1) = r(k) + K_R * (Sollwert - Messwert)
                    rate = max(
                        MIN_RATE, min(MAX_RATE, rate + K_R * (Q_TARGET - q_sum / CYCLE))
                    )
                    if override:
                        rate = MAX_RATE
                    green = CYCLE * rate / SATURATION_FLOW
                    if green > CYCLE - YELLOW - 2:  # Rot waere zu kurz: ganz gruen
                        green = CYCLE
                    cycle_t, q_sum = 0.0, 0.0
                new = (
                    "G" if cycle_t < green else "y" if cycle_t < green + YELLOW else "r"
                )

            if new != state:
                traci.trafficlight.setRedYellowGreenState(TLS_ID, new * n_links)
                state, since = new, 0.0
            red_total += dt * (state == "r")

            for key, e in (("S", SOUTH_EDGES[0]), ("W", WEST_EDGE)):
                now = set(traci.edge.getLastStepVehicleIDs(e))
                flow[key] += len(prev[key] - now)
                prev[key] = now
            if round(t / dt) % per_min == 0:
                log.writerow(
                    [
                        t,
                        round(qs_min / per_min, 1),
                        round(qw_min / per_min, 1),
                        flow["S"],
                        flow["W"],
                        round(rate) if a.mode == "alinea" else "",
                        red_total,
                    ]
                )
                flow, qs_min, qw_min = {"S": 0, "W": 0}, 0, 0
    traci.close()
    print("Gespeichert:", OUT / f"{tag}control.csv")


if __name__ == "__main__":
    main()
