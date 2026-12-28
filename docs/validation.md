# Blood-storage compatibility and validation

## 1.3.0

Run `make mixed` to measure ordered, permuted and repeated writes with
reference-map checks. `make simulate-recovery` prepares and reconciles an
isolated 64-batch run. It cannot establish machine or device durability.
The native and adapter tests cover replay capacity, ordered operations,
publication errors, queue exhaustion and draining at ticket rollover.

See the [1.3 API snapshot](api-1.3.txt), [migration notes](../CHANGELOG.md)
and [release checks](release.md).

## 1.2.0

The snapshot preflight and writer share batched layout rules. The tests
cover short space, dirty tails, writer handoff, worker completion after
cancellation, and the 65,536-key limit. Reopen an uncertain store before retrying.

For the optional [saved-input pilot](../examples/offline_pilot/main.blood),
build `blood build storage_offline_pilot.main --release -o pilot`. Run the
binary from a fresh directory containing two read-only classic PCAP copies
named `first.pcap` and `second.pcap`. It compares ordered ranges with the
record headers before and after reopen and backup restore. The generated
pilot logs belong in that disposable directory. Existing application databases
are outside this exercise.

See [release checks](release.md) and the [1.2 API snapshot](api-1.2.txt).

## Historical 1.0.0 baseline

The checked-in [two-frame log](../fixtures/v0.1.0.log) was written by
the 0.1.0 store at commit `3e223bd12e25b5fbc04a60bf6ed367a3c3094018`.
The test verifies it, replays an overwrite and deletion, compacts the
result, restores it into a fresh file and checks the values. For an
upgrade, stop the old writer, retain a copy and run `verify` before
opening. Inspect `recovery_stats` after opening. Only an incomplete final
frame is automatically truncated. Update exhaustive error matches for the
new capacity and publication outcomes.

The suite covers single-writer exclusion, atomic replacement, directory-
relative publication, a failed write to a read-only descriptor, corrupt
frames, torn tails and reference-map agreement. The recovery harness kills
child processes before and after commit, after checkpoint and after backup
publication. It then reopens the data and checks completed snapshots.
The optional worker checks the value visible at submission even if a newer
value has already been committed. Power cuts, controller caches and an
interruption inside the kernel's fsync call have not been simulated.

### Historical sample measurement

One optimized run on WSL2 ext4 with a Ryzen 9 5900X used 1.914 s for 1,000
durable single-operation commits. Grouping the same number of operations
into 125 batches of eight took 0.198 s. Reading a single key 1,000 times
took 0.799 ms individually and 0.712 ms via grouped reads. For 64, 1,024
and 4,096 distinct binary keys, 1,024 indexed reads took 0.707, 0.811 and
0.888 ms respectively. GNU time measured 3,008 KiB peak process RSS.
These are local samples and depend on storage, cache state and host load.

### Historical release checks

Linux x86-64, Blood 0.0.25 and its bundled standard library, Clang 21,
GNU Make, binutils, coreutils and Python 3 were used. Set `BLOOD` and
`BLOOD_CC` to absolute paths if required. For static linking and optional
runtime integration set `RUNTIME` to Blood-runtime 1.15.0. By default it
is the adjacent `../blood-runtime` directory.

* `make verify` passed all 13 core tests at one scheduler thread
  and all 13 again at four threads with release optimization and underflow
  guards. The ordinary release demo ran successfully.
* `make api` checks the [core package snapshot](api-1.0.txt) with 36
  declarations and the package capability manifest. It excludes optional adapters.
* `make static` ran the demo with the native Blood host. ELF inspection
  found no dynamic interpreter or shared-library dependencies.
* Run `make migration recovery benchmark adapters`. The recovery target terminates only its own isolated child processes.
* `make qualify` runs these checks and builds source and Linux x86-64
  archives with SHA-256 checksums in `.work/dist`. To verify an extracted
  archive, run `sha256sum -c SHA256SUMS` inside its root.

Python is used for test peers and release tooling only. Applications use
the Blood package directly. Use the [example manifest](../examples/storage/package.blood)
as the starting point for a path dependency.
