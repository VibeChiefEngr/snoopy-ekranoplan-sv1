# Snoopy CI.  `make fast` (seconds) | `make medium` | `make heavy` | `make all` | `make plan` (dry run) | `make status` | `make watch-once`
PY ?= ./.venv/bin/python
.PHONY: fast medium heavy all plan status watch-once baseline stamp-cad force-fast override-medium clean-work
fast medium heavy:
	$(PY) run.py $@
all:
	$(PY) run.py all
plan:
	$(PY) run.py plan heavy
status:
	$(PY) run.py status
watch-once:
	$(PY) watch.py --once
baseline:
	$(PY) run.py baseline
stamp-cad:
	$(PY) run.py stamp-cad
# bypass the previous tier's failed gates (recorded in the report):  make override-medium
override-medium:
	$(PY) run.py medium --override
force-fast:
	$(PY) run.py fast --force
clean-work:
	rm -rf work state/doit.db
