BLOOD ?= blood
BLOOD_CC ?= clang
BLOOD_OFFLINE ?= 1
BLOOD_JOBS ?= 2
BLOOD_TOOLCHAIN := 0.0.25
RUNTIME ?= ../blood-runtime
export BLOOD BLOOD_CC BLOOD_OFFLINE BLOOD_JOBS BLOOD_TOOLCHAIN
DEMO := storage_ext_demo

.PHONY: check test demo verify static
check:
	test "$$(uname -sm)" = "Linux x86_64"
	test "$$($(BLOOD) --version | awk 'NR == 1 {print $$2}')" = "$(BLOOD_TOOLCHAIN)"
	$(BLOOD) check
	$(BLOOD) lint

test: check
	BLOOD_THREADS=1 $(BLOOD) test --engine native
	BLOOD_THREADS=4 $(BLOOD) test --engine native --release --guard=underflow

demo: check
	mkdir -p .work
	$(BLOOD) build --release $(DEMO).main -o .work/$(DEMO)
	cd .work && timeout 90 ./$(DEMO)

verify: test demo

# Optional static build with the native Blood host.
static: check
	mkdir -p .work/static
	bash "$(RUNTIME)/host/host.sh" "$(CURDIR)/.work/static/bfhost.o"
	BRT_WORK="$(CURDIR)/.work/static" bash "$(RUNTIME)/host/build-hosted.sh" "$(CURDIR)/.work/static/$(DEMO)" $(DEMO).main
	readelf -lWd .work/static/$(DEMO) > .work/static/elf.txt
	! grep -E 'INTERP|NEEDED' .work/static/elf.txt
	cd .work/static && timeout 90 ./$(DEMO)

.PHONY: api package
api: check
	python3 tools/release.py

package:
	$(MAKE) api
	$(MAKE) verify
	$(MAKE) static
	python3 tools/release.py --bundle "$(RUNTIME)"

.PHONY: migration benchmark recovery
migration: check
	python3 tests/migration.py

benchmark recovery: check
	mkdir -p .work
	$(BLOOD) build storage_$@.main --release -o .work/storage_$@
	@set -eu; dir=$$(mktemp -d); (cd "$$dir" && timeout 180 "$(CURDIR)/.work/storage_$@"); rmdir "$$dir"

.PHONY: adapters
adapters: check
	RUNTIME="$(abspath $(RUNTIME))" python3 tests/adapter.py

.PHONY: qualify
qualify:
	$(MAKE) package
	$(MAKE) migration recovery benchmark adapters capacity mixed simulate-recovery

.PHONY: capacity
capacity: check
	mkdir -p .work
	$(BLOOD) build storage_capacity.main --release -o .work/storage_capacity
	@set -eu; dir=$$(mktemp -d); (cd "$$dir" && "$(CURDIR)/.work/storage_capacity"); rmdir "$$dir"

.PHONY: mixed simulate-recovery
mixed: check
	mkdir -p .work
	$(BLOOD) build storage_mixed.main --release -o .work/storage_mixed
	@set -eu; dir=$$(mktemp -d); (cd "$$dir" && "$(CURDIR)/.work/storage_mixed"); rmdir "$$dir"

simulate-recovery: check
	mkdir -p .work
	$(BLOOD) build storage_qualification.main --release -o .work/storage_qualification
	python3 tests/qualification.py
