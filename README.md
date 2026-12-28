# Blood-storage-ext

**BST1 storage and recovery** for Linux x86-64 with Blood 0.0.25.

Use Blood’s [kv](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/kv) or [bsqlite](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/bsqlite) for a new general database. This extension preserves the BST1 single-file format, replay rules, publication guarantees and coordination expected by existing applications.

Start with the [example](examples/storage/main.blood) or the [feature contracts and migration guide](docs/features.md). The 2.0 namespace is `blood_storage_ext`.

[Release changes](CHANGELOG.md) · [Verification and rollback](docs/release.md) · [Reporting issues](SECURITY.md)

A Linux x86-64 single-writer embedded key/value store written in Blood.
Use Blood 0.0.25 and its matching standard library, Clang 21 and GNU Make.
Set BLOOD and BLOOD_CC to absolute paths when needed. The Linux syscall ABI
is used directly through the native Blood FFI. No external database is required.

## Use

Open or exclusively create a store, assemble a Batch, and commit it. Each
commit writes a checksummed frame and calls fsync before updating the
in-memory index. A write or sync failure returns Uncertain and poisons the handle. Close and
reopen to resolve its outcome. Bounds rejection occurs before writing. Keys are 1–128 bytes, values up to 4096 bytes, batches
up to 16384 encoded bytes and the index up to 65536 live keys. Capacity
checks apply inserts and deletions in batch order. Lookups use a
sorted index. Insertions may shift index entries.

Use cursor and next for lexicographic iteration. The caller supplies key and
value buffers. A successful nonempty commit invalidates existing cursors.
Every opened store must be closed. The exclusive flock covers the open inode.
All writers must cooperate with locking and avoid replacing the live file.

## Format and recovery

The 16-byte little-endian frame header contains magic 0x31545342, payload
length, operation count and IEEE CRC-32 of the payload. Each operation
contains two little-endian 32-bit lengths followed by key and value bytes.
Value length 0xffffffff denotes deletion. The format remains compatible
with 0.1.0. Opening truncates an incomplete final frame and syncs the
truncation. Complete invalid frames are rejected. Verify reads without
modifying the file and reports the valid prefix and incomplete-tail status.
CRC-32 detects accidental damage and provides no authentication.

## Backups

`verify` checks frame structure and checksums. `replay_check` also applies
ordered operations to a read-only in-memory index, reporting Complete, Torn,
Corrupt, Capacity or Io with the last valid byte position and live key count.
It takes a shared lock and does not repair the source. A Complete result
establishes replayability under this build's capacity limits. `open_readonly`
opens a complete file without repairing it and rejects mutations.

`restore_publish` accepts an open trusted directory descriptor and three
simple names for the source, temporary and destination. It opens the source
read-only, writes and syncs an exclusive snapshot, reopens it for replay
validation, publishes with no replacement and syncs the directory. The caller
must exclusively control the directory and names. PublishedUnsynced means
the destination may be visible and its durability needs reconciliation.
Inspect it before retrying. Failed operations can leave a temporary file.

Compact and checkpoint write a new exclusively created file containing
live keys. Restore verifies a backup and copies it to a new exclusive file.
Publish_backup writes a temporary snapshot and uses renameat2 with
RENAME_NOREPLACE followed by directory fsync. Supply an open directory
descriptor and names on the same filesystem. The caller must control the
directory and names exclusively. Publication never replaces an existing
destination. A directory sync failure leaves publication uncertain.
Failed snapshots may leave partial temporary files for inspection and
cleanup. For manual replacement, acquire a maintenance lock and close all writers.
Use `replace_compacted` for in-place compaction under the writer lock.

The durability contract assumes a local filesystem and storage stack that
honor fsync and flock. Process termination tests do not establish power-loss
durability. Hardware, filesystem errors and crash recovery need qualification
on the deployment system.

## Build and qualification

Run `make verify` for native tests and the ordinary demo. Run `make static`
with RUNTIME pointing to the Blood-runtime 1.15.0 checkout for the native
static host demo. The optional storage_recovery and storage_benchmark
examples must run in an empty temporary directory. They create and remove
files in their working directory. The recovery example terminates child
processes before commit, after commit, after checkpoint and after backup
publication. These boundaries do not simulate power failure inside fsync.
The benchmark reports elapsed time for 1000 durable commits on the current
filesystem. Compare measurements only under equivalent conditions.

For in-place compaction, replace_compacted holds the old inode lock while
creating and locking the replacement, renames it over the source, transfers
the handle to the replacement and syncs the directory. Openers recheck inode
identity after acquiring the lock. Supply the actual parent directory descriptor
and exclusively controlled paths on the same filesystem. The available-space
check is conservative and cannot reserve space. An error before rename leaves
the original store intact and may leave a temporary file. PublishedUnsynced
means the new file is active but directory durability is uncertain.

Use prefix_cursor to scan only keys beginning with a byte prefix. Cursors
belong to one open store and are invalid after a successful commit or
replacement. get_many accepts up to 256 read_key values and writes packed
results into caller storage. Results retain input order, including duplicate
keys. Missing keys consume no space. Discard output on error.

Publication and replacement resolve names using the supplied directory
descriptor. Use simple relative names in the same trusted directory.
The new file stays locked through rename and directory synchronization.
A failed write or fsync during commit returns Uncertain and poisons the
handle. Reopen and inspect the store before retrying. A rejected bounds
check occurs before writing. Backup publication returns PublishedUnsynced
if rename succeeded but directory sync or close failed. Live replacement
returns PublishedUnsynced as its outcome when directory sync fails.

The `recovery_stats` function reports the frames and valid bytes replayed when the handle was opened and whether an incomplete tail was repaired. Later commits leave these statistics unchanged.

## Optional worker reads

Add [blood_storage_ext_runtime](adapters/runtime/) to a workspace containing
Blood-runtime 1.15.0 with the scheduler grant. Call `submit` with a
`brt_blocking.Client`, a store and a key. A missing key returns None.
Use the returned ticket to route completions, then check
`Pending.matches` before using the bytes. The runtime duplicates the
descriptor on submission. Reads refer to the committed value at that
instant. A pending read can temporarily extend the lifetime of the inode
and its lock. Finish or cancel it and drain completions before reopening.

The lower-level `locate` view borrows the descriptor only until the next
mutation or close. Never close, seek, lock or write through this view.
Commits and replacement remain synchronous.

## Bounded maintenance

`snapshot_size` counts the encoded bytes produced by the batched snapshot
writer. `replace_compacted` checks that size against available space before
writing. The check does not reserve space. Use `create_at` with a trusted
parent directory descriptor to sync a newly created directory entry.

The optional `blood_storage_ext_runtime` adapter provides `WriterQueue.new`,
`submit_commit`, `submit_replace`, `dispatch`, `finish`, `take`,
`cancel_wait`, `stop` and `drained`. Serialize access to the queue through
one coordinator. Send each dispatched command to the single worker owning the
Store. That worker calls `execute` with its trusted replacement names and
directory descriptor, then returns the outcome to the coordinator for
`finish`. Dispatch at most one command at a time. Queue capacity includes
unclaimed completions. The adapter does not start a worker thread or run
arbitrary jobs through the runtime blocking pool.

Stopping admission still requires draining accepted work and taking every
completion before closing the Store or joining the worker. Cancellation of a
queued command returns Cancelled. Cancellation of an active wait marks the
completion abandoned and leaves the operation running. Inspect its actual
outcome before retrying. After Uncertain, close and reopen the poisoned Store
and reconcile the operation. PublishedUnsynced requires inspecting the
published file and directory durability.

## Release checks

Run `make qualify` to build and check the 2.0.0 artifacts. See the
[compatibility and validation notes](docs/validation.md) for migration,
optional test dependencies and known limits. The
[API snapshot](docs/api-2.0.txt) records the package grants and declarations.
