"""Offline check of the pinned TN10 header responses.

The canonical header preimage is the pinned Rusty Kaspa header hash:
version, expanded parent-level count, each level, the three roots,
timestamp, bits, nonce, DAA score, blue score, stripped blue work, and
the pruning point. The digest is BLAKE2b-256 with the public domain key
BlockHash. This file does not contact the network.
"""
import hashlib, json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESP = HERE / "responses"
CORPUS = HERE.parents[0] / "cli-replay" / "public-tn10-same-block" / "source.json"

def hx(text):
    return bytes.fromhex(text)

def preimage(h):
    def le(n, width):
        return int(n).to_bytes(width, "little")
    raw = le(h["version"], 2) + le(len(h["parents"]), 8)
    for level in h["parents"]:
        parents = level["parentHashes"]
        raw += le(len(parents), 8) + b"".join(hx(item) for item in parents)
    for key in ("hashMerkleRoot", "acceptedIdMerkleRoot", "utxoCommitment"):
        raw += hx(h[key])
    raw += le(h["timestamp"], 8) + le(h["bits"], 4) + le(h["nonce"], 8)
    raw += le(h["daaScore"], 8) + le(h["blueScore"], 8)
    work = int(h["blueWork"], 16).to_bytes(24, "big").lstrip(b"\0")
    return raw + le(len(work), 8) + work + hx(h["pruningPoint"])

def blake(data):
    return hashlib.blake2b(data, digest_size=32, key=b"BlockHash").hexdigest()

def load(name):
    return json.loads((RESP / name).read_bytes())

def expect(label, cond):
    if not cond:
        raise SystemExit("FAIL " + label)
    print("PASS", label)

point = load("point.json")
parent = load("parent.json")
info = load("blockdag.json")
control = load("control-tip.json")
color = load("point-color.json")
known = load("known-window-single.json")
list_point = load("list-point.json")
list_parent = load("list-parent.json")
corpus = json.loads(CORPUS.read_bytes())
corpus_block = corpus["blocks"][0]

point_got = blake(preimage(point["header"]))
parent_got = blake(preimage(parent["header"]))
control_got = blake(preimage(control["header"]))
known_got = blake(preimage(known["header"]))
corpus_got = blake(preimage(corpus_block["header"]))

expect("point partial hash differs", point_got != point["verboseData"]["hash"])
expect("parent partial hash differs", parent_got != parent["verboseData"]["hash"])
expect("control full hash matches", control_got == control["verboseData"]["hash"])
expect("known single hash differs", known_got != known["verboseData"]["hash"])
expect("known corpus hash matches", corpus_got == corpus_block["verboseData"]["hash"])
expect("point one level", len(point["header"]["parents"]) == 1)
expect("parent one level", len(parent["header"]["parents"]) == 1)
expect("control sixty-one levels", len(control["header"]["parents"]) == 61)
expect("known single one level", len(known["header"]["parents"]) == 1)
expect("known corpus sixty-one levels", len(corpus_block["header"]["parents"]) == 61)
expect("same known id", known["verboseData"]["hash"] == corpus_block["verboseData"]["hash"])
expect("direct parent link", point["header"]["parents"][0]["parentHashes"][0] == parent["verboseData"]["hash"])
expect("point selected is first", point["verboseData"]["selectedParentHash"] == point["header"]["parents"][0]["parentHashes"][0])
expect("parent selected is not first", parent["verboseData"]["selectedParentHash"] != parent["header"]["parents"][0]["parentHashes"][0])
expect("color adds no levels", color["header"]["parents"] == point["header"]["parents"])
expect("transactions absent", point["transactions"] is None and parent["transactions"] is None)
expect("no smt or proof keys", "smt" not in point and "pruningProof" not in point)
expect("empty forward windows", list_point == {"blockHashes": [], "blocks": []} and list_parent == {"blockHashes": [], "blocks": []})
expect("network", info["networkName"] == "kaspa-testnet-10")
expect("api pruning point moved", info["pruningPointHash"] != point["verboseData"]["hash"])
expect("control is not the assigned point", control["verboseData"]["hash"] != point["verboseData"]["hash"])
print("point-recomputed", point_got)
print("parent-recomputed", parent_got)
print("control-recomputed", control_got)
sys.exit(0)
