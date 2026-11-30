SIM ?= verilator
TOPLEVEL_LANG = verilog
VERILOG_SOURCES = $(CURDIR)/smoke_register.sv
COCOTB_TOPLEVEL = smoke_register
COCOTB_TEST_MODULES = test_smoke_register

include $(shell cocotb-config --makefiles)/Makefile.sim
