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
  - [ /bin/sh, /usr/local/bin/dot4-day01 ]
power_state:
  mode: poweroff
  delay: now
  timeout: 30
"""
    metadata = f"instance-id: dot4-{uuid4().hex}\nlocal-hostname: dot4-local\n"
    files = {
        "REFERENCE.PY": args.project / "dot4_reference.py",
        "REGISTER.SV": args.project / "tests/smoke/smoke_register.sv",
        "TEST.PY": args.project / "tests/smoke/test_smoke_register.py",
        "MAKEFILE.": args.project / "tests/smoke/Makefile",
        "COCOTB.TGZ": args.toolchain_root / "cocotb-2.0.1.tar.gz",
        "FINDPY.WHL": args.toolchain_root / "find_libpython-0.5.1-py3-none-any.whl",
    }

    iso = PyCdlib()
    iso.new(interchange_level=3, rock_ridge="1.09", joliet=3, vol_ident="CIDATA")
    add_bytes(iso, "USERDATA.", "user-data", config.encode())
    add_bytes(iso, "METADATA.", "meta-data", metadata.encode())
    for short_name, path in files.items():
        data = path.read_bytes()
        if path.suffix in (".sv", ".py") or path.name == "Makefile":
            data = data.replace(b"\r\n", b"\n")
        add_bytes(iso, short_name, path.name, data)
    iso.write(str(args.image))
    iso.close()


if __name__ == "__main__":
    main()
