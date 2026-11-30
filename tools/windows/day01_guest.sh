#!/bin/sh
set -eu
exec > /dev/ttyS0 2>&1
trap 'rc=$?; printf "\nDOT4_DAY01_EXIT=%s\n" "$rc"' EXIT

printf '\nDOT4_BOOTSTRAP_BEGIN\n'
mount_dir=/mnt/dot4-input
mkdir -p "$mount_dir"
mount -o ro -t iso9660 /dev/sr0 "$mount_dir"

venv=/opt/dot4-venv
if ! command -v bash >/dev/null 2>&1 || [ ! -f /usr/share/verilator/include/verilated_std.sv ]; then
    apk add --no-cache --repository https://dl-cdn.alpinelinux.org/alpine/v3.23/community bash verilator-dev
fi
if ! "$venv/bin/python" -c 'import cocotb; assert cocotb.__version__ == "2.0.1"' >/dev/null 2>&1; then
    apk add --no-cache --repository https://dl-cdn.alpinelinux.org/alpine/v3.23/community \
        g++ git make perl python3-dev py3-pip py3-setuptools py3-wheel py3-virtualenv verilator
    python3 -m virtualenv --system-site-packages "$venv"
    "$venv/bin/python" -m pip --disable-pip-version-check install --no-deps \
        "$mount_dir"/find_libpython-0.5.1-py3-none-any.whl
    CFLAGS=-O0 CXXFLAGS=-O0 "$venv/bin/python" -m pip --disable-pip-version-check install \
        --no-deps --no-build-isolation "$mount_dir"/cocotb-2.0.1.tar.gz
fi
export PATH="$venv/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1

workspace=/opt/dot4-project
mkdir -p "$workspace/tests/smoke"
cp "$mount_dir/dot4_reference.py" "$workspace/dot4_reference.py"
cp "$mount_dir/smoke_register.sv" "$mount_dir/test_smoke_register.py" \
    "$mount_dir/Makefile" "$workspace/tests/smoke/"

printf '\nDOT4_VERSIONS_BEGIN\n'
printf 'Alpine Linux '; cat /etc/alpine-release
verilator --version
python --version
cocotb-config --version
g++ -dumpfullversion
make --version | head -n 1
git --version
printf 'DOT4_VERSIONS_END\n'

printf '\nDOT4_SMOKE_BEGIN\n'
cd "$workspace/tests/smoke"
make -j2 SIM=verilator
python - <<'PY'
from xml.etree.ElementTree import parse

report = parse("results.xml")
cases = report.findall(".//testcase")
assert len(cases) == 1, f"Expected one smoke test, found {len(cases)}"
assert cases[0].get("name") == "register_resets_captures_and_holds"
assert not any(child.tag in {"failure", "error", "skipped"} for child in cases[0]), "Smoke test did not pass"
print("Verified cocotb results.xml: one passing smoke test")
PY
printf 'DOT4_SMOKE_END\n'

printf '\nDOT4_REFERENCE_BEGIN\n'
cd "$workspace"
python dot4_reference.py
printf 'DOT4_REFERENCE_END\n'
