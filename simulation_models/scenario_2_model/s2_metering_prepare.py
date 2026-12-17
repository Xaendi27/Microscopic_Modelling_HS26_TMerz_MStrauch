"""Schritt 1: Szenario 2 (Roundabout Metering) aus der Basis erzeugen.

Die Basis wird nur gelesen. Im Unterordner metering entstehen:
  Network_metering.net.xml   Netz mit Ampelknoten auf der West-Zufahrt
  *_metering.rou.xml         gleiche Fahrzeuge, Routen um die neue Kante ergaenzt
  Configuration.sumocfg      Kopie der Basis-Config mit den neuen Dateien
Outputs erhalten das Praefix "s2_", damit Basisresultate nicht ueberschrieben werden.

Aufruf (der Startordner ist egal):
  python s2_metering_prepare.py --list   Zufahrten des Kreisels anzeigen (WEST_EDGE finden)
  python s2_metering_prepare.py          Szenario 2 erzeugen
"""
import math
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import sumolib

# ------------------------------------------------------------------ ANPASSEN
HERE = Path(__file__).resolve().parent
BASE_CFG = HERE / "Configuration.sumocfg"
OUT_DIR = HERE
SOUTH_EDGE = "177098124"  # letzte Kante der Sued-Zufahrt (nur fuer --list)
WEST_EDGE = "177098115"  # Zufahrt von Westen, auf der die Ampel stehen soll
SETBACK = 5.0             # m, Haltelinie der Ampel bis Haltelinie des Kreisels
# --------------------------------------------------------------------------
TLS_ID = "METER_W"
NEW_EDGE = WEST_EDGE + "_meter"   # kurzes Stueck zwischen Ampel und Kreisel


def find_option(root, *names):
    for el in root.iter():
        if el.tag in names:
            return el
    return None


def list_approaches(net):
    """Alle Zufahrten des Kreisels, in den SOUTH_EDGE muendet, mit Himmelsrichtung."""
    node = net.getEdge(SOUTH_EDGE).getToNode().getID()
    rings = [r for r in net.getRoundabouts() if node in r.getNodes()]
    if not rings:
        raise SystemExit(f"Am Ende von {SOUTH_EDGE} ist kein Kreisel im Netz markiert. "
                         "Zufahrten bitte in netedit ablesen.")
    nodes = [net.getNode(n) for n in rings[0].getNodes()]
    ring = set(rings[0].getEdges())
    cx = sum(n.getCoord()[0] for n in nodes) / len(nodes)
    cy = sum(n.getCoord()[1] for n in nodes) / len(nodes)
    names = ["O", "NO", "N", "NW", "W", "SW", "S", "SO"]
    print("Zufahrt | Richtung | Laenge m | Spuren | Kanten davor")
    for n in nodes:
        for e in n.getIncoming():
            if e.getID() in ring:
                continue
            x, y = e.getShape()[0]
            side = names[round(math.degrees(math.atan2(y - cy, x - cx)) / 45) % 8]
            before = ", ".join(f"{b.getID()} ({b.getLength():.0f} m)" for b in e.getIncoming())
            print(f"{e.getID()} | {side} | {e.getLength():.1f} | {e.getLaneNumber()} | {before}")


def main():
    base_dir = BASE_CFG.resolve().parent
    cfg = ET.parse(BASE_CFG)
    root = cfg.getroot()

    def absolute(value):
        return [(base_dir / p.strip()).resolve() for p in value.split(",") if p.strip()]

    # 1) Netz: Zufahrt teilen, Teilungsknoten wird zur Ampel
    net_el = find_option(root, "net-file", "net", "n")
    base_net = absolute(net_el.get("value"))[0]
    net = sumolib.net.readNet(str(base_net))
    if "--list" in sys.argv:
        return list_approaches(net)
    if not net.hasEdge(WEST_EDGE):
        raise SystemExit(f"Kante {WEST_EDGE!r} gibt es im Netz nicht.")
    edge = net.getEdge(WEST_EDGE)
    if edge.getLength() < SETBACK + 15:
        raise SystemExit(f"{WEST_EDGE} ist nur {edge.getLength():.1f} m lang. Nimm die Kante "
                         "davor als WEST_EDGE und setze SETBACK entsprechend kleiner.")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    patch = OUT_DIR / "split.edg.xml"
    new_net = OUT_DIR / "Network_metering.net.xml"

    # netconvert misst ab Knotenmitte, nicht ab Haltelinie: messen und nachstellen
    pos = SETBACK
    for _ in range(6):
        patch.write_text(
            f'<edges>\n  <edge id="{WEST_EDGE}">\n'
            f'    <split pos="-{pos:.2f}" id="{TLS_ID}" type="traffic_light" '
            f'idBefore="{WEST_EDGE}" idAfter="{NEW_EDGE}"/>\n  </edge>\n</edges>\n',
            encoding="utf-8")
        subprocess.run([sumolib.checkBinary("netconvert"), "-s", str(base_net), "-e", str(patch),
                        "--no-turnarounds", "true", "--offset.disable-normalization", "true",
                        "-o", str(new_net)], check=True)
        check = sumolib.net.readNet(str(new_net), withPrograms=True)
        actual = edge.getLength() - check.getEdge(WEST_EDGE).getLength()
        if abs(actual - SETBACK) < 0.1:
            break
        pos += SETBACK - actual
    print(f"Ampel steht {actual:.1f} m vor der Haltelinie des Kreisels (Soll {SETBACK:.1f} m)")
    if abs(actual - SETBACK) >= 0.5:
        print("  ACHTUNG: Abstand weicht ab, bitte in netedit kontrollieren.")
    if TLS_ID not in {t.getID() for t in check.getTrafficLights()}:
        raise SystemExit("Die Ampel fehlt im neuen Netz.")
    lost = {e.getID() for e in net.getEdges()} - {e.getID() for e in check.getEdges()}
    if lost:
        raise SystemExit(f"Kanten verloren: {sorted(lost)[:10]}")

    def n_conn(n):
        return sum(len(c) for e in n.getEdges() for c in e.getOutgoing().values())
    expected = n_conn(net) + edge.getLaneNumber()
    print(f"Verbindungen: Basis {n_conn(net)}, neu {n_conn(check)} (erwartet {expected})")
    if n_conn(check) != expected:
        print("  ACHTUNG: Abbiegebeziehungen haben sich geaendert, in netedit vergleichen.")

    # 2) Routen: hinter WEST_EDGE die neue Kante einfuegen
    def insert(match):
        out = []
        for e in match.group(2).split():
            out.append(e)
            if e == WEST_EDGE:
                out.append(NEW_EDGE)
        return match.group(1) + " ".join(out) + '"'

    rou_el = find_option(root, "route-files", "routes", "r")
    new_routes, changed = [], 0
    for src in absolute(rou_el.get("value")):
        text = src.read_text(encoding="utf-8")
        new = re.sub(r'(\sedges=")([^"]*)"', insert, text)
        changed += len(re.findall(re.escape(NEW_EDGE) + r'[\s"]', new))
        dst = OUT_DIR / src.name.replace(".rou.xml", "_metering.rou.xml")
        if dst.name == src.name:
            dst = OUT_DIR / f"metering_{src.name}"
        dst.write_text(new, encoding="utf-8")
        new_routes.append(dst.name)
    print(f"Routen ueber {WEST_EDGE}: {changed}")
    if not changed:
        raise SystemExit("Keine Route faehrt ueber WEST_EDGE. Ist es die richtige Kante/Richtung?")

    # 3) Config
    net_el.set("value", new_net.name)
    rou_el.set("value", ",".join(new_routes))
    add_el = find_option(root, "additional-files", "additional", "a")
    if add_el is not None:
        add_el.set("value", ",".join(p.as_posix() for p in absolute(add_el.get("value"))))
    gui_el = find_option(root, "gui-settings-file", "g")
    if gui_el is not None:
        gui_el.set("value", absolute(gui_el.get("value"))[0].as_posix())
    out_sec = root.find("output")
    if out_sec is None:
        out_sec = ET.SubElement(root, "output")
    for el in out_sec:
        if el.tag.endswith("output"):
            el.set("value", absolute(el.get("value"))[0].as_posix())
    if find_option(root, "output-prefix") is None:
        ET.SubElement(out_sec, "output-prefix", value="s2_")
    cfg.write(OUT_DIR / "Configuration_metering.sumocfg", encoding="utf-8", xml_declaration=True)
    print("Fertig:", OUT_DIR / "Configuration_metering.sumocfg")


if __name__ == "__main__":
    main()
