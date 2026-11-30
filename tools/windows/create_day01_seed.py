"""Create a read-only NoCloud disc for the workspace-local DOT4 test guest."""

import argparse
import base64
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from pycdlib import PyCdlib


BOOTSTRAP_DIR = Path(__file__).resolve().parent


def add_bytes(iso, short_name, name, data):
    iso.add_fp(BytesIO(data), len(data), iso_path=f"/{short_name};1", rr_name=name,
               joliet_path=f"/{name}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("image", type=Path)
    parser.add_argument("--toolchain-root", type=Path, required=True)
    parser.add_argument(
        "--suite", choices=("smoke", "dot4", "regression", "soc", "compare", "matmul", "timing", "benchmark"),
        default="smoke",
    )
    args = parser.parse_args()

    bootstrap = (BOOTSTRAP_DIR / "day01_guest.sh").read_bytes().replace(b"\r\n", b"\n")
    launch = base64.b64encode(bootstrap).decode("ascii")
    config = f"""#cloud-config
hostname: dot4-local
ssh_pwauth: false
disable_root: true
write_files:
  - path: /usr/local/bin/dot4-day01
    permissions: '0755'
    encoding: b64
    content: {launch}
runcmd:
  - [ /bin/sh, /usr/local/bin/dot4-day01, {args.suite} ]
power_state:
  mode: poweroff
  delay: now
  timeout: 30
"""
    metadata = f"instance-id: dot4-{uuid4().hex}\nlocal-hostname: dot4-local\n"
    test_folder = {
        "regression": "dot4", "compare": "dot4", "matmul": "soc",
        "timing": "soc", "benchmark": "soc",
    }.get(args.suite, args.suite)
    test_name = {
        "smoke": "test_smoke_register.py",
        "dot4": "test_dot4.py",
        "regression": "test_dot4_regression.py",
        "soc": "test_soc.py",
        "compare": "test_dot4_regression.py",
        "matmul": "test_matmul.py",
        "timing": "test_matrix_timing.py",
        "benchmark": "test_matrix_timing.py",
    }[args.suite]
    files = {
        "REFERENCE.PY": args.project / "dot4_reference.py",
        "MAKEFILE.": args.project / f"tests/{test_folder}/Makefile",
        "TEST.PY": args.project / "tests" / test_folder / test_name,
        "COCOTB.TGZ": args.toolchain_root / "cocotb-2.0.1.tar.gz",
        "FINDPY.WHL": args.toolchain_root / "find_libpython-0.5.1-py3-none-any.whl",
    }
    if args.suite == "smoke":
        files["REGISTER.SV"] = args.project / "tests/smoke/smoke_register.sv"
    else:
        files["DOT4.SV"] = args.project / "rtl/dot4.sv"
    if args.suite in ("soc", "compare", "matmul", "timing", "benchmark"):
        files["BRIDGE.SV"] = args.project / "rtl/dot4_pcpi.sv"
        files["SOC.SV"] = args.project / "rtl/dot4_soc.sv"
        files["PICO.V"] = args.project / "rtl/vendor/picorv32.v"
    if args.suite in ("soc", "compare"):
        day = "day05" if args.suite == "compare" else "day04"
        files["FW.HEX"] = args.project / "build" / day / "fw.hex"
    if args.suite == "compare":
        files["LATENCY.PY"] = args.project / "tests/dot4/test_latency.py"
        files["SOCMAKE."] = args.project / "tests/soc/Makefile"
        files["SOCTEST.PY"] = args.project / "tests/soc/test_soc.py"
    if args.suite in ("matmul", "timing", "benchmark"):
        files["SOCTEST.PY"] = args.project / "tests/soc/test_soc.py"
        files["MATRIX.JSN"] = args.project / "tests/soc/matrix_fixtures.json"
    if args.suite == "matmul":
        for depth in (5, 8):
            files[f"FWK{depth}.HEX"] = args.project / "build" / "day06" / f"k{depth}" / "fw.hex"
    if args.suite in ("timing", "benchmark"):
        files["MATMUL.PY"] = args.project / "tests/soc/test_matmul.py"
    if args.suite == "timing":
        for kernel in ("scalar", "dot4"):
            files[f"{kernel.upper()}.HEX"] = args.project / "build" / "day07" / kernel / "fw.hex"

    disc_names = {
        "SOCMAKE.": "soc.Makefile",
        "FWK5.HEX": "fw-k5.hex",
        "FWK8.HEX": "fw-k8.hex",
        "SCALAR.HEX": "fw-scalar.hex",
        "DOT4.HEX": "fw-dot4.hex",
    }
    if args.suite == "benchmark":
        for depth in (8, 17):
            for kernel in ("scalar", "dot4"):
                short_name = f"{kernel[0].upper()}{depth}.HEX"
                files[short_name] = args.project / "build/day08" / f"k{depth}" / kernel / "fw.hex"
                disc_names[short_name] = f"fw-k{depth}-{kernel}.hex"

    iso = PyCdlib()
    iso.new(interchange_level=3, rock_ridge="1.09", joliet=3, vol_ident="CIDATA")
    add_bytes(iso, "USERDATA.", "user-data", config.encode())
    add_bytes(iso, "METADATA.", "meta-data", metadata.encode())
    for short_name, path in files.items():
        data = path.read_bytes()
        if path.suffix in (".sv", ".v", ".py", ".hex") or path.name == "Makefile":
            data = data.replace(b"\r\n", b"\n")
        name = disc_names.get(short_name, path.name)
        add_bytes(iso, short_name, name, data)
    iso.write(str(args.image))
    iso.close()


if __name__ == "__main__":
    main()
