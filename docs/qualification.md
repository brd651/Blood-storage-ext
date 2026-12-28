# Storage qualification

## Workload checks

The optional `storage_mixed` example runs ascending, descending, permuted and
repeated-key workloads in an empty disposable directory. It checks a reference
map and a reopened snapshot, including deletions. It reports logical payload
bytes, log and snapshot bytes, commit sync count, checkpoint duration, peak
resident memory and logarithmic upper bounds for latency percentiles. Sync
count excludes snapshot creation and directory publication. Run the capacity
example separately to exercise the 65,536-key boundary and replay time.
The runtime adapter tests exercise a dedicated writer, queue pressure,
cancelled waits, replacement and competing openers. Queue wait cancellation
does not undo an active write.

## Disposable deployment qualification

The `storage_qualification` example never controls power or accesses a device.
Build it using the selected native compiler. Run `--prepare` from an empty,
disposable directory on the target filesystem. It exclusively creates
`blood-storage-ext-qualification`, writes and syncs batches, replaces the log,
and publishes a backup. It refuses an existing directory. Capture stdout
through an independently durable logging system on a separate failure domain.
Record the build identity, host, filesystem, mount options, device/controller
cache settings, workload and interruption point with that log.

An operator can arrange a controlled interruption using the deployment's
approved qualification procedure. The tool performs no interruption itself.
Process termination checks alone establish no power-loss guarantee.
After recovery, preserve the original files. Place the independently persisted
ACK lines, in order, in `acknowledged.txt` inside the qualification directory.
Place the persisted PUB lines, in order, in `published.txt` there, using an
empty file when no publication acknowledgement was recorded. These files
must come from the independent log. Record any incomplete final line as an
uncertain acknowledgement and exclude that line from the reconciled prefix.

Run `--reconcile` from the same parent directory. It opens the data read-only,
requires a complete replay, checks the acknowledged prefix and verifies any
acknowledged backup. Additional complete unacknowledged batches are reported
as present and require reconciliation before retry. A torn or corrupt log
causes failure without repair. Preserve evidence and investigate before any
recovery. The tool does not certify hardware durability. Repeat across
commit, replacement and backup publication boundaries on each deployment
profile, and independently verify directory persistence and recovery time.
