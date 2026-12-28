# BST1 storage and recovery

Status: normative

Use Blood’s [kv](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/kv) or [bsqlite](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/bsqlite) for a new general database. This extension preserves the BST1 single-file format, replay rules, publication guarantees and coordination expected by existing applications.

## Feature contracts

| Feature | Required behavior | Implementation | Verification |
|---|---|---|---|
| File ownership | Open relative to a trusted directory. Keep the writer lock until close and expose a read-only path. | [store](../packages/storage_ext/store.blood), [linux](../packages/storage_ext/linux.blood) | [store](../packages/storage_ext/store_tests.blood) |
| Commit | Validate the complete batch before append, checksum the BST1 payload and publish only after the requested durability step. | [batch](../packages/storage_ext/batch.blood), [commit](../packages/storage_ext/commit.blood), [index](../packages/storage_ext/index.blood) | [batch](../packages/storage_ext/batch_tests.blood), [commit](../packages/storage_ext/commit_tests.blood) |
| Lookup | Bound value reads by caller capacity. Preserve binary key order and prefix and range boundaries. | [read](../packages/storage_ext/read.blood), [cursor](../packages/storage_ext/cursor.blood) | [cursor](../packages/storage_ext/cursor_tests.blood), [runtime/read](../adapters/runtime/read_tests.blood) |
| Recovery | Separate structural verification from replay under a specific capacity limit. Reject corrupt records. | [recovery](../packages/storage_ext/recovery.blood), [verification](../packages/storage_ext/verification.blood) | [recovery](../packages/storage_ext/recovery_tests.blood), [verification](../packages/storage_ext/verification_tests.blood) |
| Snapshots | Retain the previous generation through publication. Report uncertainty after rename if directory sync fails. | [snapshot](../packages/storage_ext/snapshot.blood), [backup](../packages/storage_ext/backup.blood), [replacement](../packages/storage_ext/replacement.blood) | [snapshot](../packages/storage_ext/snapshot_tests.blood), [backup](../packages/storage_ext/backup_tests.blood), [replacement](../packages/storage_ext/replacement_tests.blood) |
| Restore | Check the input, open relative to the directory and refuse replacement of an existing destination. | [restore](../packages/storage_ext/restore.blood) | [restore](../packages/storage_ext/restore_tests.blood) |
| Runtime | Keep the submitted read’s original inode alive and serialize bounded writes with completion tickets. | [runtime/read](../adapters/runtime/read.blood), [runtime/writer](../adapters/runtime/writer.blood) | [runtime/read](../adapters/runtime/read_tests.blood), [runtime/writer](../adapters/runtime/writer_tests.blood) |

## Migration from 1.x

Use `blood_storage_ext` from `packages/storage_ext`. The project directory is `blood-storage-ext`. Update every dependency name, source path and qualified reference, including optional adapters. The [example manifest](../examples/storage/package.blood) shows the current grants.

Update path dependencies and imports. Existing BST1 files need no conversion. Keep format changes separate from the package rename. Reconcile visible but unsynced publications before retrying.

For current declarations use `blood map --sig --in packages` and `blood show`. See [validation](validation.md) for the qualification steps.
