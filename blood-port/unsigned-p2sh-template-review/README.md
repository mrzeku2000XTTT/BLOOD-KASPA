# Offline public P2SH template inspector

One native Blood CLI joins the useful parts of Grok's [multisig builder #64](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/64), [redeem push #65](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/65), [script commitment #69](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/69), and [typed Borsh layout #72](https://github.com/mrzeku2000XTTT/BLOOD-KASPA/pull/72) without importing their standalone runtimes.

The CLI accepts two public hex strings: a Borsh ScriptPublicKey and an unsigned push script. Version is little-endian u16; script length is little-endian u32. It demands an exact frame and a standard version-0 P2SH script, uses main's pinned script parser to locate the final pushed redeem script, compares its BLAKE2b-256 digest to the committed digest, and describes a matching constructor grammar: canonical 1–20-key Schnorr or ECDSA multisig with a nonzero threshold. A Kaspa script outside this subset is **not reviewed**, not invalid. Keys are opaque bytes. A 65,536-byte cap per input and 64-push cap per envelope are local policy. The CLI echoes neither arguments nor public-key bytes.

    inspector inspect-public BORSH_SPK_HEX PUSH_SCRIPT_HEX

An output such as **2-of-4 Schnorr, commitment matches** means a matching template, not authenticated identities, valid signatures, a verified spend, funds, UTXO ownership, execution, synchronization, or block acceptance. Only use published or synthetic input; CLI arguments may be visible to local processes. The built program has no RPC, filesystem, wallet, signer or network access.

Reproduce from the repository root with Blood 0.0.22 and its native release toolchain:

    python3 blood-port/unsigned-p2sh-template-review/verify.py --blood /absolute/path/to/blood --receipt /tmp/template-verify.json

The verifier builds in a temporary workspace, checks the original main parser by SHA-256, then compares actual CLI output to independently constructed Python/stdlib hash fixtures and expected error results. Parsing just the final push misses malformed prefixes; comparing only template shape misses commitment mismatches. Separate negative controls cover each boundary. Do not use this offline pilot as transaction authorization.

Independent architect rerun in fresh network/PID namespace reproduced the full 22-case JSON receipt byte-for-byte. Three VM and three native release tests, check/lint0.
