# TN10 legacy transaction covenant authorization context

Independent Blood content review of the stable v2.3.0 covenant input groups and nine transaction-context introspection opcodes: 0xcb, 0xcc, 0xcf, 0xd0, 0xd1, 0xd2, 0xd3, 0xd5 and 0xd6. Version-zero inputs can refer to a previously established covenant; version-zero outputs cannot create covenant bindings. Groups use actual input order, distinguish absent covenant IDs from present zero hashes, and derive each input's budget independently. Unsupported shape, missing/ambiguous previous outputs, invalid indices, and meter overflow fail closed.

The source-pinned verifier compiles actual upstream grouping and opcode method bodies against a small typed harness, cross-checks their results with the Blood implementation, and independently verifies an original non-covenant signed archival transaction. This is a bounded content review, not a complete transaction validator. The historical custom-pruning archive has skip-PoW and non-TN10 configuration; it never authorizes a current TN10 candidate. The current captured candidate exercises the unresolved-current-input path.

Run from this directory inside a full blood-port checkout with the sibling modules in place:

    python3 verify.py --upstream /path/to/pinned/kaspa-v2.3.0 --native

Requires Blood 0.0.22, Rust 1.95.0, native Clang/LLD and the official Kaspa source at commit 2607c4629fe3eddad4e957247c6955358fc96e04. The verifier checks exact reference/dependency hashes before compiling. No network, signer, keys, state mutation, or live admission.
