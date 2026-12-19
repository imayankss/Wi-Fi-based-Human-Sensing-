PYTHON ?= python
export OPENBLAS_NUM_THREADS := 1
export OMP_NUM_THREADS := 1
export MKL_NUM_THREADS := 1

.PHONY: reproduce test serve offline mac-helper

reproduce: mac-helper
	$(PYTHON) -m sensing.fetch
	$(PYTHON) -m sensing.data
	$(PYTHON) -m sensing.posture
	$(PYTHON) -m sensing.train_pose
	$(PYTHON) -m sensing.run
	$(PYTHON) -m sensing.breath
	$(PYTHON) -m pytest -q
	$(PYTHON) -m sensing.bundle

test:
	$(PYTHON) -m pytest -q

serve:
	$(PYTHON) -m http.server 3000 --bind 127.0.0.1 --directory web

offline:
	$(PYTHON) -m sensing.bundle

mac-helper:
	$(PYTHON) -m mac.package
