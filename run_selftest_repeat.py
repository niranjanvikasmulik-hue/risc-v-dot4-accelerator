"""Verify reset and repeat for both DOT4 settings and the four-pin board top."""

from run_selftest import run_check


if __name__ == "__main__":
    run_check(18, "test_selftest_repeat", ("dot4_board_top.sv",))
