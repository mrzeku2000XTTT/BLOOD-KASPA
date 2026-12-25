"""Generate Blood replay fixtures from the user's pinned upstream six JSONs.

The original inputs and four expected fields are copied independently;
no color algorithm is used by this generator to choose expected colors.
"""
import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SOURCE = HERE.parents[1] / "testing/integration/testdata/dags"
OUT = HERE / "fixture_tests.blood"


def generated():
    source = '''// Generated from the six upstream testing/integration/testdata/dags/*.json.
// Input topology/hash IDs and expected answer fields are separate.
namespace kaspa.ghostdag

fn fixture_work_le() -> Vec<u8> {
    // Pinned TestConsensus short-window rule: MAINNET genesis bits 0x1d02ca33.
    // All six fixture DAGs are <661 vertices, below the overridden minimum
    // window size, so every header inherits these bits from selected parent.
    let target = std.bigint.BigInt.from_u64(182835).shl(208)
    let numerator = std.bigint.BigInt.one().shl(256)
    let denominator = std.bigint.BigInt.add(target,std.bigint.BigInt.one())
    let work = try { std.bigint.BigInt.div(numerator,denominator)? }
        catch { std.DivByZero {} => std.bigint.BigInt.zero() }
    let out: Vec<u8> = []
    for i in 0..24 {
        out.push((work.shr(i*8).to_u64_wrapping() & 255).to_u8())
    }
    move out
}

fn fixture_keys(ids: [str]) -> Vec<BlockKey> {
    let work = fixture_work_le()
    let keys: Vec<BlockKey> = []
    for id in ids {
        // Rust ghostdag_test::string_to_hash uses UTF-8 then pads with zero.
        let h: Vec<u8> = []
        for i in 0..32 {
            if i < id.len() { h.push(id.byte(i)) }
            else { h.push(0) }
        }
        keys.push(BlockKey { hash: move h, own_work_le: work.clone() })
    }
    move keys
}

fn expected_fixture_work(score: u64) -> Vec<u8> {
    // Independent integer oracle: Python confirms floor(2^256/(target+1))
    // = 1539502703. All blocks have that own work on the short fixture window.
    let n: u64 = 1539502703 * score
    let out: Vec<u8> = []
    for i in 0..24 {
        if i < 8 { out.push(((n >> (8*i)) & 255).to_u8()) }
        else { out.push(0) }
    }
    move out
}

test "exact short-window work for pinned mainnet bits" {
    assert fixture_work_le() == expected_fixture_work(1)
}
'''
    total = 0
    provenance = []
    for p in sorted(SOURCE.glob("dag*.json")):
        raw = p.read_bytes()
        dag = json.loads(raw)
        assert len(dag["Blocks"]) <= 30
        ids = [dag["GenesisID"]]+[b["ID"] for b in dag["Blocks"]]
        assert len(ids) == len(set(ids))
        assert all(len(x.encode("utf8")) <= 32 for x in ids)
        row = {h:i for i,h in enumerate(ids)}
        edges = []
        offsets = [0,0]
        for i,b in enumerate(dag["Blocks"],1):
            parents = [row[x] for x in b["Parents"]]
            assert all(0 <= x < i for x in parents)
            edges.extend(parents)
            offsets.append(len(edges))
        n = len(ids)
        source += f'\n// {p.name} SHA256 {hashlib.sha256(raw).hexdigest()}\n'
        source += f'test "upstream {p.stem} all original fields and exact fixture work" {{\n'
        source += "    let keys = fixture_keys("+json.dumps(ids)+")\n"
        source += f'    let .Some(rows) = color_dag(keys,{offsets},{edges},{dag["K"]}) else {{ assert false; return }}\n'
        source += f'    assert rows.len() == {n}\n'
        source += f'    assert rows[0].selected_parent == {n}\n'
        source += '    assert rows[0].blues.len() == 0 && rows[0].reds.len() == 0\n'
        source += '    assert rows[0].blue_score == 0 && rows[0].blue_work_le == expected_fixture_work(0)\n'
        for i,b in enumerate(dag["Blocks"],1):
            source += f'    // Block {b["ID"]}\n'
            source += f'    assert rows[{i}].selected_parent == {row[b["ExpectedSelectedParent"]]}\n'
            for field, expected in (("blues","ExpectedBlues"),("reds","ExpectedReds")):
                want = [row[h] for h in b[expected]]
                if want:
                    source += f'    assert rows[{i}].{field} == {want}\n'
                else:
                    source += f'    assert rows[{i}].{field}.len() == 0\n'
            source += f'    assert rows[{i}].blue_score == {b["ExpectedScore"]}\n'
            source += f'    assert rows[{i}].blue_work_le == expected_fixture_work({b["ExpectedScore"]})\n'
        source += "}\n"
        total += n-1
        provenance.append((p.name,n-1,hashlib.sha256(raw).hexdigest()))
    assert total == 84 and len(provenance) == 6
    return source, provenance


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    text, provenance = generated()
    if args.check:
        assert OUT.read_text() == text, "generated fixture tests changed; regenerate"
    else:
        OUT.write_text(text)
    print("Six DAGs, 84 non-genesis blocks and six genesis records")
    for name,count,sha in provenance:
        print(name,count,sha)
