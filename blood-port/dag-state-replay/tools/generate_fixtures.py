"""Use the pinned archive's six original fixtures as independent input/answer data.

No GHOSTDAG implementation here. Parent hashes are original textual IDs,
zero-padded by Blood, while expected row indexes come from fixture answers.
"""
import argparse
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parents[1]
SOURCE=HERE.parents[1]/"testing/integration/testdata/dags"
OUT=HERE/"fixture_replay_tests.blood"
DEPENDENCY=HERE.parent/"ghostdag-coloring/coloring.blood"
COPY=HERE/"coloring_dependency.blood"

def generate():
    out='''// Generated from six original upstream testing/integration/testdata/dags JSONs.
namespace kaspa.dagstate

fn fixture_hash(id: str) -> Vec<u8> {
    let h: Vec<u8> = []
    for i in 0..32 {
        if i<id.len() { h.push(id.byte(i)) } else { h.push(0) }
    }
    move h
}
fn fixture_parents(ids: [str]) -> Vec<u8> {
    let bytes: Vec<u8> = []
    for id in ids { for b in fixture_hash(id) { bytes.push(b) } }
    move bytes
}
fn fixture_work() -> Vec<u8> {
    // The pinned TestConsensus short-window rule keeps genesis bits
    // 0x1d02ca33 for every fixture row (all <661 vertices).
    let target = std.bigint.BigInt.from_u64(182835).shl(208)
    let numerator = std.bigint.BigInt.one().shl(256)
    let denominator = std.bigint.BigInt.add(target,std.bigint.BigInt.one())
    let w = try { std.bigint.BigInt.div(numerator,denominator)? }
        catch { std.DivByZero {} => std.bigint.BigInt.zero() }
    let out: Vec<u8> = []
    for i in 0..24 { out.push((w.shr(i*8).to_u64_wrapping()&255).to_u8()) }
    move out
}
fn expected_fixture_work(score: u64) -> Vec<u8> {
    // Independent integer oracle from pinned genesis compact target.
    let amount = score*1539502703
    let out: Vec<u8> = []
    for i in 0..24 {
        if i<8 { out.push(((amount>>(8*i))&255).to_u8()) } else { out.push(0) }
    }
    move out
}
'''
    total=0
    files=[]
    for p in sorted(SOURCE.glob("dag*.json")):
        raw=p.read_bytes()
        dag=json.loads(raw); blocks=dag["Blocks"]; n=len(blocks)
        genesis=dag["GenesisID"]; rowmap={genesis:0}
        assert n<=30
        for i,b in enumerate(blocks,1):
            assert b["ID"] not in rowmap and all(h in rowmap for h in b["Parents"])
            rowmap[b["ID"]]=i
        sha=hashlib.sha256(raw).hexdigest()
        out += f'\n// {p.name} sha256 {sha}\ntest "original {p.stem} incremental admission and midpoint final reopen" {{\n'
        out += '    let work = fixture_work()\n    assert work == expected_fixture_work(1)\n'
        out += f'    let .Some(s) = initialize({dag["K"]},fixture_hash({json.dumps(genesis)}),work) else {{ assert false; return }}\n'
        for i,b in enumerate(blocks,1):
            hid=json.dumps(b["ID"]); parents=json.dumps(b["Parents"])
            out += f'    // Row {i}: {b["ID"]}\n'
            out += f'    assert accepted_at(admit(mut s,fixture_hash({hid}),work,fixture_parents({parents})),{i})\n'
            out += f'    let .Some(c{i}) = result(s,{i}) else {{ assert false; return }}\n'
            out += f'    assert c{i}.selected_parent == {rowmap[b["ExpectedSelectedParent"]]}\n'
            for field,expected in (("blues","ExpectedBlues"),("reds","ExpectedReds")):
                answer=[rowmap[x] for x in b[expected]]
                out += f'    assert c{i}.{field} == {answer}\n' if answer else f'    assert c{i}.{field}.len() == 0\n'
            out += f'    assert c{i}.blue_score == {b["ExpectedScore"]}\n'
            out += f'    assert c{i}.blue_work_le == expected_fixture_work({b["ExpectedScore"]})\n'
            out += f'    assert lookup(s,fixture_hash({hid})) == .Some({i})\n'
            # Semantic idempotence and bytes unchanged at every prefix.
            out += f'    let snap{i} = snapshot(s)\n'
            out += f'    assert known_at(admit(mut s,fixture_hash({hid}),work,fixture_parents({parents})),{i})\n'
            out += f'    assert snapshot(s) == snap{i}\n'
            if i==n//2 or i==n:
                out += f'    let .Some(r{i}) = restore(snap{i}) else {{ assert false; return }}\n'
                out += f'    assert snapshot(r{i}) == snap{i}\n'
                out += f'    s = move r{i}\n'
        out += f'    assert count(s) == {n+1}\n}}\n'
        total+=n;files.append((p.name,n,sha))
    assert total==84 and len(files)==6
    return out,files

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--check",action="store_true")
    args=ap.parse_args()
    out,files=generate()
    orig=DEPENDENCY.read_bytes()
    if args.check:
        assert COPY.read_bytes()==orig,"coloring dependency drift"
        assert OUT.read_text()==out,"generated fixture drift"
    else:
        COPY.write_bytes(orig);OUT.write_text(out)
    print("Coloring dependency SHA-256",hashlib.sha256(orig).hexdigest())
    print("6 original DAGs, 84 new block admissions + 6 genesis, 84 idempotent duplicates, 12 mid/final reopen checks")
    for f,n,sha in files:print(f,n,sha)
