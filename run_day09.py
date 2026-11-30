"""Synthesize and route the two registered DOT4 modes on the same ECP5 target."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parent
TOP = "dot4_timing"
SOURCES = ("dot4.sv", "dot4_timing.sv")
MODES = {"serial": 0, "parallel": 1}
PART = "LFE5U-25F-6CABGA256"
TARGET_MHZ = 50
PNR_SEED = 42


def measure(mode, folder):
    netlist = json.loads((folder / "unit.json").read_text(encoding="utf-8"))
    cells = Counter(cell["type"] for cell in netlist["modules"][TOP]["cells"].values())
    timing = json.loads((folder / "timing.json").read_text(encoding="utf-8"))
    (clock, fmax), = timing["fmax"].items()
    edge = f"posedge {clock}"
    match, = [item["path"] for item in timing["critical_paths"]
              if item["from"] == item["to"] == edge]
    period_ns = sum(segment["delay"] for segment in match)
    achieved = fmax["achieved"]
    if fmax["constraint"] != TARGET_MHZ or not math.isclose(1000 / period_ns, achieved, abs_tol=0.02):
        raise ValueError(f"{mode}: routed path and clock report disagree")

    utilization = timing["utilization"]
    launch, capture = match[0]["from"], match[-1]["to"]
    return {
        "mode": mode,
        "PARALLEL": MODES[mode],
        "LUT4": cells["LUT4"],
        "TRELLIS_FF": cells["TRELLIS_FF"],
        "MULT18X18D": cells["MULT18X18D"],
        "CCU2C": cells["CCU2C"],
        "routed_TRELLIS_COMB": utilization["TRELLIS_COMB"]["used"],
        "routed_TRELLIS_FF": utilization["TRELLIS_FF"]["used"],
        "routed_MULT18X18D": utilization["MULT18X18D"]["used"],
        "routed_TRELLIS_IO": utilization["TRELLIS_IO"]["used"],
        "target_mhz": TARGET_MHZ,
        "fmax_mhz": f"{achieved:.3f}",
        "period_ns": f"{period_ns:.3f}",
        "slack_ns": f"{1000 / TARGET_MHZ - period_ns:.3f}",
        "timing": "PASS" if achieved >= TARGET_MHZ else "FAIL",
        "path_start": f"{launch['cell']}.{launch['port']}",
        "path_end": f"{capture['cell']}.{capture['port']}",
    }


def run_tool(command, folder, log_path, env):
    with log_path.open("wb") as log:
        result = subprocess.run(command, cwd=folder, env=env, stdout=log, stderr=subprocess.STDOUT)
    if result.returncode:
        tail = log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]
        raise RuntimeError(f"{Path(command[0]).name} failed ({result.returncode}) in {folder.name}\n"
                           + "\n".join(tail))


def run_flow(yosys, nextpnr, output):
    sources = {name: (ROOT / "rtl" / name).read_text(encoding="utf-8").encode("utf-8")
               for name in SOURCES}
    settings = {
        "top": TOP,
        "device": PART,
        "target_mhz": TARGET_MHZ,
        "placer_seed": PNR_SEED,
        "pins": "automatically assigned, no LPF",
        "source_format": "UTF-8 with LF line endings",
        "sources_sha256": {f"rtl/{name}": sha256(contents).hexdigest()
                           for name, contents in sources.items()},
        "commands": {},
    }
    env = os.environ.copy()
    env.setdefault("YOWASP_CACHE_DIR", str(output.parent / "yowasp-cache"))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="dot4-ecp5-", dir=output.parent) as work:
        staging = Path(work)
        versions = [subprocess.check_output([exe, flag], cwd=staging, env=env,
                                            stderr=subprocess.STDOUT, text=True).strip()
                    for exe, flag in ((yosys, "-V"), (nextpnr, "--version"))]
        (staging / "tool-versions.txt").write_text("\n".join(versions) + "\n", encoding="utf-8")
        rows = []
        for mode, parallel in MODES.items():
            folder = staging / mode
            folder.mkdir()
            for name, contents in sources.items():
                (folder / name).write_bytes(contents)
            synth = ("read_verilog -sv dot4.sv dot4_timing.sv; "
                     f"chparam -set PARALLEL {parallel} {TOP}; "
                     f"synth_ecp5 -top {TOP} -json unit.json; stat")
            pnr = [
                "--25k", "--package", "CABGA256", "--speed", "6", "--freq", str(TARGET_MHZ),
                "--seed", str(PNR_SEED), "--lpf-allow-unconstrained", "--timing-allow-fail",
                "--json", "unit.json", "--report", "timing.json", "--textcfg", "routed.config",
            ]
            synthesis = ["-l", "yosys.log", "-p", synth]
            settings["commands"][mode] = {
                "yosys": [Path(yosys).name, *synthesis],
                "nextpnr": [Path(nextpnr).name, *pnr],
            }
            print(f"Synthesizing {mode} (PARALLEL={parallel})", flush=True)
            run_tool([yosys, *synthesis], folder, folder / "yosys-console.log", env)
            print(f"Routing {mode} on {PART}", flush=True)
            run_tool([nextpnr, *pnr], folder, folder / "nextpnr.log", env)
            row = measure(mode, folder)
            rows.append(row)
            print(f"{mode} {row['timing']} at {TARGET_MHZ} MHz, Fmax {row['fmax_mhz']} MHz", flush=True)

        (staging / "settings.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        with (staging / "comparison.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        for mode in MODES:
            destination = output / mode
            destination.mkdir(parents=True, exist_ok=True)
            for name in ("yosys.log", "unit.json", "nextpnr.log", "timing.json", "routed.config"):
                (staging / mode / name).replace(destination / name)
        for name in ("tool-versions.txt", "settings.json", "comparison.csv"):
            (staging / name).replace(output / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--yosys", default="yowasp-yosys")
    parser.add_argument("--nextpnr", default="yowasp-nextpnr-ecp5")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "build" / "day09")
    args = parser.parse_args()
    yosys, nextpnr = shutil.which(args.yosys), shutil.which(args.nextpnr)
    if not yosys or not nextpnr:
        parser.error("Provide Yosys and nextpnr ECP5 on PATH or pass full executable paths")
    try:
        run_flow(str(Path(yosys).resolve()), str(Path(nextpnr).resolve()), args.output_dir.resolve())
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Day 9 flow stopped\n{error}\n")
    print(f"Saved verified routing statistics to {args.output_dir / 'comparison.csv'}")


if __name__ == "__main__":
    main()
