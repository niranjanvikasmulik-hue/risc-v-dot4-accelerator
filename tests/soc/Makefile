SIM ?= verilator
PARALLEL ?= 0
DOT4_TRACE ?= 1
SIM_BUILD ?= sim_build/parallel-$(PARALLEL)$(if $(filter 0,$(DOT4_TRACE)),-no-trace)
TOPLEVEL_LANG = verilog
PROJECT_ROOT := $(abspath ../..)
VERILOG_SOURCES = $(PROJECT_ROOT)/rtl/vendor/picorv32.v \
                  $(PROJECT_ROOT)/rtl/dot4.sv \
                  $(PROJECT_ROOT)/rtl/dot4_pcpi.sv \
                  $(PROJECT_ROOT)/rtl/dot4_soc.sv
COCOTB_TOPLEVEL = dot4_soc
COCOTB_TEST_MODULES = test_soc
export PYTHONPATH := $(PROJECT_ROOT):$(PYTHONPATH)
export DOT4_SOC_PARALLEL := $(PARALLEL)
CUSTOM_SIM_DEPS += $(CURDIR)/fw.hex

ifeq ($(SIM),verilator)
COMPILE_ARGS += -GPARALLEL="1'b$(PARALLEL)"
ifeq ($(DOT4_TRACE),1)
EXTRA_ARGS += --trace --trace-structs --trace-depth 2
endif
endif

include $(shell cocotb-config --makefiles)/Makefile.sim
