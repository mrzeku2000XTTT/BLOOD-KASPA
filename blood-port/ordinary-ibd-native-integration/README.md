# Ordinary IBD receiver in the native Blood node

BK-IVY-RECONCILE-001, exact reviewed PR #19 and canonical main integration.
This additive, opt-in package reuses the shared native node session and
parser. It does **not** replace the frozen verified baseline, start a server,
connect to public peers, commit current chain state, or claim live sync.

The publication base is `e92799b88f240d2413a6d310ac3ae37d7d09b0a5`,
PR19 head `cd7a85cc388c8bc97fdc77b3132e6155faadd8c9` (unmerged),
official reference `2607c4629fe3eddad4e957247c6955358fc96e04`. See
`ARCHITECT-REPORT.md` for the exact scope, tests and limitations.

## Reproduction

Use a local exact original Rusty Kaspa checkout, pinned Blood 0.0.22
toolchain, Clang 19.1.7 and protoc 3.21.12 with the existing main stage
requirements. The fixture generator consumes only the pinned public original
archive, original compiled Rust case roster and main's existing serializer.
No binary, generated fixture bytes, external endpoint, token, or credential
is part of this package.

```sh
python3 -B stage.py --out /local/work/stage
python3 -B fixture.py --upstream /pinned/rusty-kaspa --out /local/work/cases.bin
cd /local/work/stage
blood check native-node proof-reference
blood test proof-reference --engine vm -k 'vm actual genesis shape'
blood test proof-reference --engine native --release -k 'vm actual genesis shape'
blood build kaspa.tn10_native_node.main --release -o /local/work/node
cd /path/to/ordinary-ibd-native-integration
python3 -B verify_binary.py --bin /local/work/node \
  --archive /local/work/cases.bin --receipt /local/work/receipt.json
```

`stage.py` checks all 402 frozen baseline source fingerprints and
`canonical-runtime.patch` applies the exact previously verified PR19
two-source scope plus one explicit diagnostic entry registration. The other
two new staged files are contained here. The 404 final source files (403 Blood files plus LICENSE) match the compiled candidate byte-for-byte. For this publication the complete 402-input stage, patched source ledger, fixture regeneration and native process controls were rerun. See the report for evidence and scope.

During fixture review the ordinary protocol callback inputs are simulated
within a content-addressed reconstructed historical capture; no independent
authority can escape the review. The same actual native runtime still
restricts its existing live local reference collector to configured-genesis
empty no-op. A genuinely authenticated nonempty current IBD flow is still
missing and must be implemented separately from this verified boundary.
