"""Offline differential checks against independent Python dict state transitions.

Usage: python3 verify_transitions.py /absolute/path/to/blood [vm|native]
No network, DB, signatures, or real funds. The Python model is not a
Rust execution or a consensus validator.
"""
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile

def literal(data):
    return "[" + ",".join(map(str, data)) + "]"

def main():
    exe = str(Path(sys.argv[1]).resolve())
    engine = sys.argv[2] if len(sys.argv) > 2 else "vm"
    if engine not in ("vm", "native"):
        raise SystemExit("Expected vm or native")
    here = Path(__file__).resolve().parent
    rng = random.Random(230_009)
    lines = ["namespace kaspa.utxostate"]
    for trial in range(24):
        def new_key():
            return (rng.randbytes(32), rng.getrandbits(32))

        def record(key, score):
            return (
                key, rng.getrandbits(64), rng.getrandbits(16),
                rng.randbytes(rng.randrange(1, 8)), score, bool(rng.getrandbits(1)),
                rng.randbytes(32) if rng.getrandbits(1) else None,
            )

        def fmt(r):
            (txid, ix), amount, version, script, score, coinbase, covenant = r
            cid = ".None" if covenant is None else ".Some(" + literal(covenant) + ")"
            return (f"Record {{ tx_id: {literal(txid)}, index: {ix}, amount: {amount}, "
                    f"script_version: {version}, script: {literal(script)}, daa_score: {score}, "
                    f"coinbase: {str(coinbase).lower()}, covenant_id: {cid} }}")

        def rows(records):
            return "[" + ",".join(fmt(r) for r in records) + "]"

        state = {}
        for i in range(4):
            key = new_key()
            assert key not in state
            state[key] = record(key, i)
        lines += [f'test "independent state trace {trial}" {{',
                  f"    let .Ok(s0) = from_rows({rows(state.values())}) else {{ assert false; return }}"]
        for step in range(1, 4):
            chosen = rng.sample(list(state), 2)
            old = [state.pop(k) for k in chosen]
            # Reaccept one old outpoint in a different DAA context and create a
            # different key. Every key is explicit, no economic validation.
            new = [record(chosen[0], step + 100), record(new_key(), step + 100)]
            for val in new:
                assert val[0] not in state
                state[val[0]] = val
            expected = list(state.values())
            rng.shuffle(expected)
            lines += [
                f"    let d{step} = Diff {{ remove: {rows(old)}, add: {rows(new)} }}",
                f"    let .Ok(s{step}) = apply(s{step-1},d{step}) else {{ assert false; return }}",
                f"    let .Ok(e{step}) = from_rows({rows(expected)}) else {{ assert false; return }}",
                f"    assert equal(s{step},e{step})",
                f"    assert count(s{step}) == {len(state)}",
            ]
        lines += [
            "    let .Ok(r2) = revert(s3,d3) else { assert false; return }",
            "    assert equal(r2,s2)",
            "    let .Ok(r1) = revert(r2,d2) else { assert false; return }",
            "    assert equal(r1,s1)",
            "    let .Ok(r0) = revert(r1,d1) else { assert false; return }",
            "    assert equal(r0,s0)",
            "}"
        ]
    with tempfile.TemporaryDirectory(prefix="blood-utxo-state-") as folder:
        dest = Path(folder)
        for name in ("package.blood", "state.blood"):
            shutil.copyfile(here / name, dest / name)
        (dest / "oracle_tests.blood").write_text("\n".join(lines) + "\n")
        subprocess.run([exe, "test", "--engine", engine, "--timeout", "90"], cwd=dest, check=True)
    print("24 deterministic independent traces; 72 forward transitions and 72 reverse transitions.")

if __name__ == "__main__":
    main()
