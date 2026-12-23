PYTHON ?= python3
ARCHIVE ?=

.PHONY: all check
all:
	$(PYTHON) tools/rebuild.py "$(ARCHIVE)" build/ax88179a-r4.bin

check:
	$(PYTHON) -B tools/check_hooks.py build/ax88179a-r4.bin
	$(CC) -std=c11 -Wall -Wextra -Werror -Iinclude src/trace.c tests/trace_test.c -o build/trace-test
	./build/trace-test

.PHONY: ss-init check-ss-init
ss-init:
	$(PYTHON) -B tools/build_ss_init.py
check-ss-init: ss-init
	test -f "$(HARDWARE)/work/efuse-review/analog_cpu.py"
	bash "$(HARDWARE)/work/rx-timing/ghidra-ss/check.sh" "$(CURDIR)"
	PYTHONPATH="$(HARDWARE)/work/efuse-review" $(PYTHON) -B tests/ss_init.py

.PHONY: recovered check-recovered
recovered:
	$(PYTHON) -B tools/r4_asm.py
check-recovered: recovered
	$(PYTHON) -B tests/verify_recovered.py
	$(PYTHON) -B tests/ep0.py
	$(CC) -std=c11 -Wall -Wextra -Werror -Iinclude src/ep0_r4.c tests/ep0_r4.c -o build/ep0-test
	./build/ep0-test

.PHONY: ss-recovery check-ss-recovery
ss-recovery: recovered
	$(PYTHON) -B tools/build_ss_recovery.py

check-ss-recovery: ss-recovery
	$(PYTHON) -B tests/ss_recovery.py

.PHONY: check-drop-trace
check-drop-trace: recovered
	$(PYTHON) -B tools/drop_markers.py
	$(PYTHON) -B tests/trace_r4_drop.py
	$(PYTHON) -B tests/check_drop_markers.py

.PHONY: check-ep0-window
check-ep0-window: recovered
	$(PYTHON) -B tools/ep0_markers.py
	$(PYTHON) -B tests/trace_ep0_window.py
	$(PYTHON) -B tests/check_ep0_markers.py

.PHONY: ss-v2 check-ss-v2 decode-ss-v2
ss-v2: recovered
	$(PYTHON) -B tools/build_ss_v2.py
decode-ss-v2: ss-v2
	bash tools/ghidra/check_ss_v2.sh
check-ss-v2: ss-v2
	$(PYTHON) -B tests/ss_v2.py

.PHONY: ss-v3 check-ss-v3 decode-ss-v3
ss-v3: recovered
	$(PYTHON) -B tools/build_ss_v3.py
check-ss-v3: ss-v3
	$(PYTHON) -B tests/ss_v3.py
decode-ss-v3: ss-v3
	bash tools/ghidra/check_ss_v3.sh

.PHONY: ss-v4 check-ss-v4 decode-ss-v4
ss-v4: recovered
	$(PYTHON) -B tools/build_ss_v4.py
check-ss-v4: ss-v4
	$(PYTHON) -B tests/ss_v4.py
decode-ss-v4: ss-v4
	bash tools/ghidra/check_ss_v4.sh

.PHONY: ss-v5 check-ss-v5 decode-ss-v5
ss-v5: recovered
	$(PYTHON) -B tools/build_ss_v5.py
check-ss-v5: ss-v5
	$(PYTHON) -B tests/ss_v5.py
decode-ss-v5: ss-v5
	bash tools/ghidra/check_ss_v5.sh

.PHONY: ss-v6 check-ss-v6 decode-ss-v6
ss-v6: recovered
	$(PYTHON) -B tools/build_ss_v6.py
check-ss-v6: ss-v6
	$(PYTHON) -B tests/ss_v6.py
decode-ss-v6: ss-v6
	bash tools/ghidra/check_ss_v6.sh

.PHONY: ss-v7 check-ss-v7 decode-ss-v7
ss-v7: recovered
	$(PYTHON) -B tools/build_ss_v7.py
check-ss-v7: ss-v7
	$(PYTHON) -B tests/ss_v7.py
decode-ss-v7: ss-v7
	bash tools/ghidra/check_ss_v7.sh

.PHONY: ss-v8 check-ss-v8 decode-ss-v8
ss-v8: recovered
	$(PYTHON) -B tools/build_ss_v8.py
check-ss-v8: ss-v8
	$(PYTHON) -B -u tests/ss_v8.py
decode-ss-v8: ss-v8
	bash tools/ghidra/check_ss_v8.sh
