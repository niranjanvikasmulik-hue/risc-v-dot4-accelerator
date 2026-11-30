SIM ?= verilator
PARALLEL ?= 0
SIM_BUILD ?= sim_build/parallel-$(PARALLEL)
TOPLEVEL_LANG = verilog
PROJECT_ROOT := $(abspath ../..)
VERILOG_SOURCES = $(PROJECT_ROOT)/rtl/dot4.sv
COCOTB_TOPLEVEL = dot4
COCOTB_TEST_MODULES = test_dot4
export PYTHONPATH := $(PROJECT_ROOT):$(PYTHONPATH)
export DOT4_PARALLEL := $(PARALLEL)
export DOT4_RESET_AFTER_CYCLES ?= $(if $(filter 1,$(PARALLEL)),1,2)

ifeq ($(SIM),verilator)
COMPILE_ARGS += -GPARALLEL="1'b$(PARALLEL)"
EXTRA_ARGS += --trace --trace-structs
endif

include $(shell cocotb-config --makefiles)/Makefile.sim
