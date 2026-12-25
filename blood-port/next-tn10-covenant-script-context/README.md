# TN10 contextual covenant script execution

A source-hash-pinned overlay of the prior general Blood script interpreter. It adds legacy v0 spent-output covenant grouping, proper storage plurality, nine covenant introspection operations, and explicit content-only/no-current-authority results without modifying a verified earlier package. Existing v1, general script and signed public fixtures remain regression coverage.

The bounded pinned Rust oracle compiles upstream covenant grouping, nine covenant opcodes, equality/verify/conditional bodies, meter methods and storage-mass formula in an isolated typed harness. Its small literal-push/program harness is not the full Rust engine. It tests real whole programs within that restricted set, exact resource charges and error outcomes; includes the published legacy non-covenant signature, wrong key, and existing five v1 programs. No new signatures created. The actual current captured TN10 transaction still has no authenticated accepted-past spent output: execute_current refuses rather than using caller state or an archive as authority.

Run with complete sibling modules:

    python3 verify.py --upstream /path/to/pinned/kaspa-v2.3.0 --native

Blood 0.0.22, Rust 1.95.0, native Clang/LLD, and pinned Kaspa commit 2607c4629fe3eddad4e957247c6955358fc96e04. The verifier generates the new interpreter in an isolated staging tree. This is not a production general-script acceptance engine, does not grant live admission, does not mutate state and does not contact peers or access keys.
