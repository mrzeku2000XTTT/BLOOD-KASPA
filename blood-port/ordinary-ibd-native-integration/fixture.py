"""Regenerate exact historical KBRHCS01 input from pinned public evidence.
Uses main's serializer, not another header parser. No live peer or network.
"""
import argparse,gzip,hashlib,json,runpy,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
P=argparse.ArgumentParser();P.add_argument("--blood-port",type=Path,default=HERE.parent);P.add_argument("--upstream",required=True,type=Path);P.add_argument("--protoc",default="protoc");P.add_argument("--out",required=True,type=Path);A=P.parse_args()
R=json.loads((HERE/"fixture-roster.json").read_text());root=A.upstream.resolve()
sha=lambda b:hashlib.sha256(b).hexdigest()
le=lambda n:int(n).to_bytes(8,"little")
blob=lambda b:le(len(b))+b
for p,s in R["pins"].items():assert sha((root/p).read_bytes())==s,p
serializer=A.blood_port.resolve()/"peer-header-transport/verify_headers.py"
assert sha(serializer.read_bytes())=="8ed9a967957bf7700147c4219f845f12ff23664ebbcd4547b530ae8d8af851dc"
helper=runpy.run_path(str(serializer),run_name="pinned_header_fixture")
q=helper["quote"]
archive=root/next(x for x in R["pins"] if x.endswith(".gz"))
with gzip.open(archive,"rt") as f:
    assert json.loads(next(f))["skip_proof_of_work"]
    headers=[json.loads(next(f))["header"] for _ in range(1200)]
texts=[];ids=[]
for row in headers:
    h=dict(version=row["version"],levels=[list(map(bytes.fromhex,v)) for v in row["parentsByLevel"]],
           merkle=bytes.fromhex(row["hashMerkleRoot"]),accepted=bytes.fromhex(row["acceptedIdMerkleRoot"]),
           commitment=bytes.fromhex(row["utxoCommitment"]),timestamp=row["timestamp"],bits=row["bits"],
           nonce=row["nonce"],daa=row["daaScore"],blue=row["blueScore"],
           work=int(row["blueWork"],16).to_bytes(24,"big").lstrip(b"\0"),pruning=bytes.fromhex(row["pruningPoint"]))
    hid=helper["digest"](helper["make_preimage"](h));assert hid.hex()==row["hash"]
    ids.append(hid);texts.append(helper["header_text"](h))
def pb(t):
    c=[A.protoc,"-I"+str(root/"protocol/p2p/proto")]
    raw=subprocess.check_output(c+["--encode=protowire.KaspadMessage","messages.proto"],input=t.encode("ascii"))
    decoded=subprocess.check_output(c+["--decode=protowire.KaspadMessage","messages.proto"],input=raw)
    assert raw==subprocess.check_output(c+["--encode=protowire.KaspadMessage","messages.proto"],input=decoded)
    return raw
pack=b"KBRHCS01"+le(len(R["cases"]));cache={}
for c in R["cases"]:
    req=pb(f'requestHeaders {{lowHash {{bytes:{q(ids[c["low"]])}}} highHash {{bytes:{q(ids[c["high"]])}}}}} request_id:{c["route"]}')
    acks=[pb(("addresses {}" if i==c["wrong_ack"] else "requestNextHeaders {}")+f' request_id:{c["ack_route"]}') for i in range(1,c["acks"]+1)]
    frames=[]
    for f in c["frames"]:
        k=(f["field"],f["route"],tuple(f["rows"]))
        if k not in cache:
            t="blockHeaders { "+" ".join("blockHeaders {"+texts[i]+"}" for i in f["rows"])+" }" if f["field"]==41 else "DoneHeaders {}"
            cache[k]=pb(t+f' response_id:{f["route"]}')
        frames.append(cache[k])
    pack+=blob(req)+le(len(acks))+b"".join(blob(x) for x in acks)+le(len(frames))+b"".join(blob(x) for x in frames)
assert len(pack)==4911881 and sha(pack)=="ba73e52d213731c1989be9a342622b4dc27d69bc9f3b82fa9a905a1a5c6fa0cd"
assert not A.out.exists();A.out.write_bytes(pack)
print("Exact 1,200 original header IDs, 18 original frozen case groups, 4,911,881 bytes; archive SHA-256",sha(pack))
