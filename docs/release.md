# Verifying a release

Use Linux x86-64, Blood 0.0.25 with its matching standard library and Clang. Place Blood-runtime 1.15.0 beside the library as `blood-runtime` for the static path. Run `make qualify` in a clean checkout. Each application should keep its actual deployment limits and a known-good build.

- Review the [migration notes](features.md) and compare against the appropriate Git tag for older releases. `make api` compares the current compiler declarations and adapter source signatures and permissions to `docs/api-2.0.txt`. Inspect the diff before accepting changes. The adapter snapshot supplements consumer builds.
- Qualification includes native tests with one thread and an optimized four-thread pass with underflow guards. No external peer is linked into the package. The optional static demo uses the native Blood host. Check the executable link map and `prebuilt/build.json` inside the kit.
- Verify the distribution with `sha256sum -c *-2.0.0-SHA256SUMS` inside `.work/dist`. Extract into a new directory, verify the inner `SHA256SUMS`, and run the demo in an empty working directory.
- Compare application outputs, peak resource use and recovery against the previous build, including constrained I/O and cancellation. Drain accepted work before switching. On discrepancy, stop new work, retain evidence, revert the application and configuration, and verify the previous data or backup before resuming. Resolve any uncertain write before retrying.

Keep deployment and review evidence separate from source compatibility. A successful build alone does not qualify a specific machine, device, security use or durability guarantee.
