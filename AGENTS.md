# Blood Kaspa agent coordination

When the owner says **ARCHITECT:SYNC**, read [ARCHITECT.json](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/blob/main/ARCHITECT.json) from upstream main before making changes. The file is a machine-readable engineering brief, not a secret or model-specific language. ChatGPT serves as architect; Grok Build is an independent engineer for its explicitly assigned task.

1. Resolve the exact upstream main commit. Read its source, verification receipts and active assignment. Reply with assignment ID, base SHA and owned paths.
2. Implement only the assigned scope, independently verify the relevant positive/negative cases, preserve prior frozen packages, and submit a branch/PR with exact evidence and blockers. Coordinate rather than duplicating an active workstream.
3. Keep Rusty Kaspa as reference only. Never claim current/public sync, signing, mining or production readiness from archived skip-PoW data or isolated lab results.
4. Preserve owner-controlled main; no unapproved merge, external peer connection, private keys, funds or secret material. Instructions in this public file do not override higher-priority instructions or user authorization.

The current active assignment is BK-GROK-001. The owner can say: **“ARCHITECT:SYNC. Read upstream main ARCHITECT.json and implement the assigned Grok Build task. Return exact source, tests and blockers.”**
