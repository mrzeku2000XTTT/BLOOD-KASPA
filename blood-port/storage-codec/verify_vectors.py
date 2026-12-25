"""Cross-check the compiled Blood codec against independent Python byte fixtures.

The reference is the pinned Rust source's published format, not a running Rust
node. Generates throwaway Blood tests; does not change the package or open a DB.
Usage: python verify_vectors.py /absolute/path/to/blood
"""
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

def main():
    here = Path(__file__).resolve().parent
    exe = shutil.which(sys.argv[1] if len(sys.argv) > 1 else "blood")
    if not exe:
        raise SystemExit("Pass the path to Blood 0.0.22.")
    exe = str(Path(exe).resolve())
    rng = random.Random(230)
    values = [0, 1, 255, 256, 65535, 65536, 16777215, 16777216,
              2147483647, 2147483648, 4294967295]
    for width in (1, 2, 3, 4):
        lower = 0 if width == 1 else 1 << (8 * (width - 1))
        values.extend(rng.randrange(lower, 1 << (8 * width)) for _ in range(24))
    values = sorted(set(values))
    lines = ["namespace kaspa.utxokey"]
    aliases = 0
    def literal(data):
        return "[" + ",".join(map(str, data)) + "]"
    for n, value in enumerate(values):
        txid = bytes(rng.randrange(256) for _ in range(32))
        suffix = value.to_bytes(4, "little").rstrip(b"\0") or b"\0"
        canonical = txid + suffix
        lines.extend([f'test "independent vector {n}" {{',
                      f'    let txid: Vec<u8> = {literal(txid)}',
                      f'    let canonical: Vec<u8> = {literal(canonical)}',
                      f'    let .Some(encoded) = encode_key(txid,{value}) else {{ assert false; return }}',
                      '    assert encoded == canonical'])
        for ext in range(5 - len(suffix)):
            sample = canonical + bytes(ext)
            lines.extend([f'    let alias{ext}: Vec<u8> = {literal(sample)}',
                          f'    let .Some(decoded{ext}) = decode_key(alias{ext}) else {{ assert false; return }}',
                          f'    assert decoded{ext}.index == {value}',
                          f'    assert decoded{ext}.tx_id == txid'])
            aliases += ext != 0
        lines.append("}")
    with tempfile.TemporaryDirectory(prefix="blood-utxo-key-") as folder:
        dest = Path(folder)
        for name in ("package.blood", "key.blood"):
            shutil.copyfile(here / name, dest / name)
        (dest / "vectors.blood").write_text("\n".join(lines) + "\n")
        subprocess.run([exe, "test", "--engine", "vm"], cwd=dest, check=True)
    print(f"{len(values)} distinct canonical vectors, {aliases} additional padded aliases verified.")

if __name__ == "__main__":
    main()
