# Selected-chain plan for the post-26 store

North Star: one independent Blood node speaks the Kaspa protocol on the Kaspa network. This package does not raise the parity score. It stays at 26.

The post-26 store already selected original Custom450 row 691. This is the selected-chain plan for appending original row 695 onto that tip. The disk plan is three map operations at index 234: write the reverse entry for `c490e1883e118a260ba4f9a761f6c237156d574199373125315837010d489eb8`, write the forward entry for the same tip, and set the highest index. The selected index grows from 234 entries to 235. Nothing already selected is removed.

The seven-operation walk from row 692 to row 695 is a refusal. That plan deletes settled row 692 and rewrites row 691. It is not the disk plan for this generation.

`verify_plan.py` imports the existing selected-reorg reference. It does not reimplement MuHash or chain walking, and it does not call rustc. The pinned archive gzip is `b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970`. The 691-to-695 forward diff stays `59b40b09484b7c388a149a2d36634281182949e022dedc14de458baedb1c7e9f`, with 1,164 rows then 1,172, roots `e43a9b9d0da32c5c445b8b22ff56647b021c179ce2f1b6dff974a3b4fa45a022` and `bc200127f74e8ffbda9d3567a8bdf380bdc04e5614cfed2d13512117be585812`. Changed shards are exactly 19, 22, 26, 28, 30, 42, and 44. `extension.bin` is the 6,144-byte extension `f3208999e0297d7aa1e32eea35634dfa60b2f5c60ad3faa389afcb2a90591d95`, written only when that hash matches.

Blood disk execution is still outstanding. No physical marker, `reorg_disk.blood`, or `nonzero.blood` bytes are written here. Native Blood was not executed. The original fixture skips proof of work. There is no current authority.

## Run

```sh
python -B blood-port/next-tn10-nonzero-append-plan/verify_plan.py --reference C:\Users\mrzek\src\rusty-kaspa-v2.3.0
```

`--repo` defaults to the blood-port directory. The script checks the archive digest before reading it. It does not download or open a socket.
