#!/bin/sh
set -eu
exec > /dev/ttyS0 2>&1

suite=${1:-smoke}
regression_checks='check_masks_extremes_and_seed check_three_cycle_stall check_reset_cancels_request'
case "$suite" in
    smoke)
        day=DAY01; section=SMOKE; label=smoke
        module=test_smoke_register
        expected=register_resets_captures_and_holds
        ;;
    dot4)
        day=DAY02; section=DOT4; label=DOT4
        module=test_dot4
        expected=directed_vectors
        ;;
    regression)
        day=DAY03; section=REGRESSION; label='DOT4 regression'
        module=test_dot4_regression
        expected=$regression_checks
        ;;
    soc)
        day=DAY04; section=SOC; label='PicoRV32 firmware'
        module=test_soc
        expected=firmware_stores_dot4_result
        ;;
    compare)
        day=DAY05; label='DOT4 comparison'
        module=test_dot4_regression
        expected="$regression_checks measure_unit_latency"
        ;;
    matmul)
        day=DAY06; label='DOT4 matrix multiply'
        module=test_matmul
        expected=firmware_multiplies_matrix
        ;;
    timing)
        day=DAY07; label='timed matrix multiply'
        module=test_matrix_timing
        expected=timed_matrix_job
        ;;
    benchmark)
        day=DAY08; label='cycle benchmark'
        module=test_matrix_timing
        expected=timed_matrix_job
        ;;
    *) printf 'Unknown test suite: %s\n' "$suite" >&2; exit 2 ;;
esac
trap 'rc=$?; printf "\nDOT4_%s_EXIT=%s\n" "$day" "$rc"' EXIT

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
test_dir="$workspace/tests/$suite"
mkdir -p "$test_dir"
cp "$mount_dir/dot4_reference.py" "$workspace/dot4_reference.py"
cp "$mount_dir/Makefile" "$test_dir/Makefile"
cp "$mount_dir/$module.py" "$test_dir/$module.py"
if [ "$suite" = smoke ]; then
    cp "$mount_dir/smoke_register.sv" "$test_dir/"
else
    mkdir -p "$workspace/rtl"
    cp "$mount_dir/dot4.sv" "$workspace/rtl/dot4.sv"
fi
if [ "$suite" = soc ] || [ "$suite" = compare ] || [ "$suite" = matmul ] ||
   [ "$suite" = timing ] || [ "$suite" = benchmark ]; then
    mkdir -p "$workspace/rtl/vendor"
    cp "$mount_dir/picorv32.v" "$workspace/rtl/vendor/"
    cp "$mount_dir/dot4_pcpi.sv" "$mount_dir/dot4_soc.sv" "$workspace/rtl/"
    if [ "$suite" = compare ]; then
        soc_dir="$workspace/tests/compare_soc"
        mkdir -p "$soc_dir"
        cp "$mount_dir/soc.Makefile" "$soc_dir/Makefile"
        cp "$mount_dir/test_soc.py" "$soc_dir/"
        cp "$mount_dir/test_latency.py" "$test_dir/"
        cp "$mount_dir/fw.hex" "$soc_dir/fw.hex"
    elif [ "$suite" = matmul ] || [ "$suite" = timing ] || [ "$suite" = benchmark ]; then
        cp "$mount_dir/test_soc.py" "$mount_dir/matrix_fixtures.json" "$test_dir/"
        if [ "$suite" = timing ] || [ "$suite" = benchmark ]; then
            cp "$mount_dir/test_matmul.py" "$test_dir/"
        fi
    else
        cp "$mount_dir/fw.hex" "$test_dir/fw.hex"
    fi
fi

printf '\nDOT4_VERSIONS_BEGIN\n'
printf 'Alpine Linux '; cat /etc/alpine-release
verilator --version
python --version
cocotb-config --version
g++ -dumpfullversion
make --version | head -n 1
git --version
printf 'DOT4_VERSIONS_END\n'

run_test() (
    cd "$1"
    test_section=$2
    mode=$3
    artifact_prefix=$4
    trace_enabled=$5
    printf '\nDOT4_%s_BEGIN\n' "$test_section"
    rm -f results.xml dump.vcd
    make -j2 SIM=verilator "PARALLEL=$mode" "COCOTB_TEST_MODULES=$module" "DOT4_TRACE=$trace_enabled"
    python - "$expected" "$label" <<'PY'
import sys
from xml.etree.ElementTree import parse

expected_names, label = sys.argv[1:]
expected = sorted(expected_names.split())
report = parse("results.xml")
cases = report.findall(".//testcase")
found = sorted(case.get("name", "") for case in cases)
assert found == expected, f"Unexpected {label} tests: {found} != {expected}"
for case in cases:
    bad = {"failure", "error", "skipped"} & {child.tag for child in case}
    assert not bad, f'{case.get("name")}: {bad}'
quantity = "one" if len(cases) == 1 else len(cases)
suffix = "" if len(cases) == 1 else "s"
print(f"Verified cocotb results.xml: {quantity} passing {label} test{suffix}")
PY
    printf 'DOT4_%s_END\n' "$test_section"
    if [ "$suite" != smoke ]; then
        printf '\nDOT4_%sRESULTS_BEGIN\n' "$artifact_prefix"
        cat results.xml
        printf '\nDOT4_%sRESULTS_END\n' "$artifact_prefix"
        if [ "$trace_enabled" = 1 ]; then
            test -s dump.vcd
            printf '\nDOT4_%sVCD_BEGIN\n' "$artifact_prefix"
            cat dump.vcd
            printf '\nDOT4_%sVCD_END\n' "$artifact_prefix"
        fi
    fi
)

run_timed_modes() (
    firmware_stem=$1
    section_prefix=$2
    cp "$mount_dir/$firmware_stem-scalar.hex" "$test_dir/fw.hex"
    export DOT4_TIMED_MODE=scalar
    run_test "$test_dir" "$section_prefix"SCALAR 0 "$section_prefix"SCALAR_ 0
    cp "$mount_dir/$firmware_stem-dot4.hex" "$test_dir/fw.hex"
    export DOT4_TIMED_MODE=serial_dot4
    run_test "$test_dir" "$section_prefix"SERIAL_DOT4 0 "$section_prefix"SERIAL_DOT4_ 0
    export DOT4_TIMED_MODE=parallel_dot4
    run_test "$test_dir" "$section_prefix"PARALLEL_DOT4 1 "$section_prefix"PARALLEL_DOT4_ 0
)

if [ "$suite" = compare ]; then
    module=test_dot4_regression,test_latency
    run_test "$test_dir" UNIT_SERIAL 0 UNIT_SERIAL_ 1
    run_test "$test_dir" UNIT_PARALLEL 1 UNIT_PARALLEL_ 1
    module=test_soc
    expected=firmware_stores_dot4_result
    label='PicoRV32 firmware'
    run_test "$soc_dir" SOC_SERIAL 0 SOC_SERIAL_ 1
    run_test "$soc_dir" SOC_PARALLEL 1 SOC_PARALLEL_ 1
elif [ "$suite" = matmul ]; then
    for depth in 5 8; do
        cp "$mount_dir/fw-k$depth.hex" "$test_dir/fw.hex"
        export DOT4_MATRIX_K=$depth
        run_test "$test_dir" "K${depth}_SERIAL" 0 "K${depth}_SERIAL_" 0
        run_test "$test_dir" "K${depth}_PARALLEL" 1 "K${depth}_PARALLEL_" 0
    done
elif [ "$suite" = timing ]; then
    export DOT4_MATRIX_K=8
    run_timed_modes fw ''
elif [ "$suite" = benchmark ]; then
    for depth in 8 17; do
        export DOT4_MATRIX_K=$depth
        for trial in 1 2; do
            run_timed_modes "fw-k$depth" "K${depth}_R${trial}_"
        done
    done
else
    run_test "$test_dir" "$section" 0 '' 1
fi
if [ "$suite" = smoke ]; then
    printf '\nDOT4_REFERENCE_BEGIN\n'
    cd "$workspace"
    python dot4_reference.py
    printf 'DOT4_REFERENCE_END\n'
fi
