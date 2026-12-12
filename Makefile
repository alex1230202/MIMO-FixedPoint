PYTHON ?= python
.PHONY: all sim test synth report verify replay
all: report
sim:
	$(PYTHON) sweep.py
test: sim
	$(PYTHON) isolate.py
	$(PYTHON) -m unittest -v
verify:
	$(PYTHON) verify.py
replay: sim
	$(PYTHON) replay.py
synth:
	$(PYTHON) synth.py
report: test verify replay synth
	$(PYTHON) report.py
