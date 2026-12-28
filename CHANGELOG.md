# Blood-storage

## 1.3.0

Separate structural verification from capacity-aware read-only replay.
Add `open_readonly`, directory-relative restore with no replacement and
directory sync, mixed workload and recovery tools. Fix ticket selection
at the unsigned generation limit.

Existing BST1 files retain their format. Use `replay_check` before relying
on a backup. Treat `PublishedUnsynced` as a visible result with uncertain
durability and reconcile before retrying. Follow the
[qualification procedure](docs/qualification.md) for deployment testing.

## 1.2.0

Uses the snapshot writer's layout for sizing, adds read-only restore, explicit durable creation, batched snapshots and bounded maintenance commands with a single writer. Failed commits can have uncertain outcomes. Verify deployment storage separately for power-loss guarantees.

The source kit includes the 1.0 API baseline and the current core and adapter snapshot. Rebuild consumers with the selected compiler. Existing source entry points remain available.
