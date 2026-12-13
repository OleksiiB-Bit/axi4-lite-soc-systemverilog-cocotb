SIM ?= icarus
TOPLEVEL_LANG ?= verilog
COMPILE_ARGS += -g2012

VERILOG_SOURCES += $(PWD)/axi_lite_slave.sv
TOPLEVEL = axi_lite_slave
COCOTB_TEST_MODULES = test_axi_lite_slave

include $(shell cocotb-config --makefiles)/Makefile.sim
