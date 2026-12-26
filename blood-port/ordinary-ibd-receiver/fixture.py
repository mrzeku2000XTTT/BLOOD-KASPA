"""Reconstruct the pinned Custom450 ordinary header range and encode with protoc."""
import gzip
import hashlib
import json
import runpy
import subprocess
from itertools import islice

from stage import HERE, checked

ARCHIVE = "testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz"
PINS = {
    "protocol/p2p/proto/p2p.proto": "6d372d73c5b4148b6ff8bfce8967135e03807e660efe295815dee93397bfc4c4",
    "protocol/flows/src/v10/request_headers.rs": "f4273f53bdbcfebaf4a7650f0159c29595600d3241d14d5bee092595197cb8a9",
    "consensus/src/processes/sync/mod.rs": "6fd4c4e8ff27381ffcf31dc93523443f9ab25d57b4e397fe297fa7b9b79c31fc",
    "consensus/src/model/stores/ghostdag.rs": "9d031f8e587fb7de2015b39ac694d30a6b0c7da0a2e6b5b74a28ce750d328bb4",
}


def batches(rows):
    # Exact retained prefix only. All ancestors in this prefix are blue.
    index = {h["hash"]: i for i, h in enumerate(rows)}
    def key(i):
        return int(rows[i]["blueWork"], 16), rows[i]["hash"]

    past = [{0}]
    selected = [None]
    for i, h in enumerate(rows[1:], 1):
        parents = [index[x] for x in h["parentsByLevel"][0]]
        assert all(p < i for p in parents)
        selected.append(max(parents, key=key))
        past.append({i}.union(*(past[p] for p in parents)))
        assert len(past[i]) - 1 == h["blueScore"]

    chain = [1199]
    while chain[-1]:
        chain.append(selected[chain[-1]])
    chain.reverse()
    low = 0
    result = []
    while low != 1199:
        out = []
        last = low
        for i in chain[chain.index(low) + 1:]:
            parent = selected[i]
            group = [parent] + sorted(past[i] - past[parent] - {i}, key=key)
            # Rust checks the merge-set budget BEFORE filtering low's past.
            if len(out) + len(group) > 1024:
                break
            out.extend(x for x in group if x not in past[low])
            last = i
        assert last != low
        out.append(last)
        result.append(out)
        low = last
    assert [(len(batch), batch[-1]) for batch in result] == [(1025, 1026), (173, 1199)]
    assert set(result[0] + result[1]) == past[1199] - {0}
    assert len(past[1199]) == 1199
    return result


def generate(root):
    for name, pin in PINS.items():
        checked(root / name, pin)
    archive = root / ARCHIVE
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == "b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970"
    with gzip.open(archive, "rt") as stream:
        assert json.loads(next(stream))["skip_proof_of_work"]
        rows = [json.loads(line)["header"] for line in islice(stream, 1200)]

    first, second = batches(rows)
    serializer = HERE.parent / "peer-header-transport/verify_headers.py"
    checked(serializer, "8ed9a967957bf7700147c4219f845f12ff23664ebbcd4547b530ae8d8af851dc")
    oracle = runpy.run_path(str(serializer))
    texts = []
    for row in rows:
        h = dict(version=row["version"], levels=[list(map(bytes.fromhex, v)) for v in row["parentsByLevel"]],
                 merkle=bytes.fromhex(row["hashMerkleRoot"]), accepted=bytes.fromhex(row["acceptedIdMerkleRoot"]),
                 commitment=bytes.fromhex(row["utxoCommitment"]), timestamp=row["timestamp"],
                 bits=row["bits"], nonce=row["nonce"], daa=row["daaScore"], blue=row["blueScore"],
                 work=bytes.fromhex(row["blueWork"]).lstrip(b"\x00"), pruning=bytes.fromhex(row["pruningPoint"]))
        assert oracle["digest"](oracle["make_preimage"](h)).hex() == row["hash"]
        texts.append("blockHeaders {" + oracle["header_text"](h) + "}")
    # Conservative upper bound on the original sender's size estimate.
    for group in (first, second):
        assert sum(512 + sum(12 + 36*len(q) for q in rows[i]["parentsByLevel"]) for i in group) < 20*1024*1024

    def pack(ids):
        return subprocess.check_output(
            ["protoc", "-I" + str(root / "protocol/p2p/proto"), "--encode=protowire.BlockHeadersMessage", "p2p.proto"],
            input="\n".join(texts[i] for i in ids).encode())

    prefix = pack(first[:-1])
    tail = pack(first[-1:])
    extra = pack(second[:1])
    rest = pack(second)
    assert prefix + tail == pack(first)
    pairs = b"".join(bytes.fromhex(rows[i]["hash"] + rows[i]["hashMerkleRoot"]) for i in first + second)
    assert hashlib.sha256(pairs).hexdigest() == "739b7f8ee594a2b799e6d772cec67ff70b4edefc1710c9b9ce7619e714501eff"
    print("Verified 1200 IDs. Ordered batches 1025 + 173. ID/root pairs SHA-256", hashlib.sha256(pairs).hexdigest(), flush=True)
    return dict(prefix1024=prefix, last_one=tail, extra_one=extra, remaining173=rest,
                expected_pairs=pairs, low_id=bytes.fromhex(rows[0]["hash"]), sink_id=bytes.fromhex(rows[1199]["hash"]))


def render(data):
    lines = ["namespace kaspa.ibd", """
priv fn read_hex_bytes(mut out:Vec<u8>,v:[u8]) {
    for i in 0..v.len()/2 {
        let a=v[2*i]
        let b=v[2*i+1]
        out.push((if a<=57 {a-48} else {a-87})*16+(if b<=57 {b-48} else {b-87}))
    }
}
"""]
    for name, raw in data.items():
        lines.append(f"priv fn {name}()->Vec<u8> {{\n    let out:Vec<u8>=[]")
        for pos in range(0, len(raw), 8192):
            lines.append(f'    read_hex_bytes(mut out,b"{raw[pos:pos+8192].hex()}")')
        lines.append("    move out\n}")
    return "\n".join(lines) + "\n"
