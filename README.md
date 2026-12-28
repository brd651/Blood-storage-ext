# Blood storage

A native Blood, Linux x86-64 append-only key/value store. The library uses
the Linux syscall entry point and has no third-party dependencies. One writer
holds an exclusive nonblocking file lock. Keys are limited to 128 bytes and
values to 4096 bytes. A batch holds up to 16384 encoded bytes.

Open a store, populate a Batch, and commit it. A commit writes a checksummed
transaction frame and calls fsync before publishing its index changes. Opening
replays frames into an in-memory key index. Incomplete trailing frames are
truncated and synced. Complete invalid frames cause a corruption error.
A failed commit poisons the handle until it is closed and reopened.

Checkpoint writes live keys to a new exclusive file and syncs each transaction.
It leaves the original unchanged. The caller must arrange atomic publication
and directory synchronization if replacing a production file. Failed
checkpoints may leave a partial destination file. Close every opened handle.
The log is intended for a single host and local filesystems with working
flock and fsync semantics. CRC-32 detects accidental corruption only.

Import [`blood_storage`](packages/storage/). The [example](examples/storage/) includes the package dependency and a runnable self-check.

## Build on Linux x86-64

Use Blood 0.0.25 with its bundled standard library, Clang 21, GNU Make
and coreutils. Set `BLOOD` and `BLOOD_CC` if they are outside PATH.
`make verify` checks the workspace, runs the native tests at one thread,
repeats them optimized at four threads with underflow guards and runs
the release example. The example exits silently on success.

```sh
make verify
.work/storage_demo
```

For a separate static build, set `RUNTIME` to a local blood-runtime 1.15.0
checkout and run `make static` with GNU binutils installed. The default
path is `../blood-runtime`. The target links the example with the native
Blood Linux host and checks the executable for dynamic dependencies.
