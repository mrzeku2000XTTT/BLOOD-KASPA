#!/usr/bin/env python3
"""Regenerate/check public protocol vectors and run offline Blood admission driver."""
import argparse,hashlib,importlib.util,json,os,runpy,shutil,struct,subprocess,sys,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent
PORT=D.parent
UPSTREAM=PORT.parent
PREV=PORT/"peer-sync-checkpoint"
SCHEMA=UPSTREAM/"protocol/p2p/proto"
sys.dont_write_bytecode=True
EXTRA={
 "core-workspace/pow":("pow","package pow target"),
 "core-workspace/ghostdag":("ghostdag","package coloring"),
 "core-workspace/body":("canonical-body","package parse"),
 "block-validation":("isolation","package isolation"),
 "contextual-header-validation":("header-context","package context"),
 "reachability":("reachability","package reachability"),
 "selected-parent-order":("order","package order"),
 "daa-consensus-check":("daa","package check daa candidate"),
 "header-consensus-pipeline":("header-pipeline","package pipeline"),
 "transaction-validation":("transaction-validation","package validation"),
 "block-body-validation":("body-isolation","package body_isolation"),
 "block-admission-pipeline":("admission","package admission"),
 "block-admission-queue":("queue","package queue"),
}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def provenance_paths():
    base=[PREV/"verify_checkpoint.py",PREV/"SESSION-SOURCE-SHA256.txt",PREV/"CAPTURE-FIXTURE-SHA256.txt",
          PREV/"fixtures/genesis-capture.json",PREV/"session/session.blood",PREV/"session/package.blood",
          PORT/"cli-replay/public-tn10-same-block/source.json",PORT/"cli-replay/public-tn10-same-block/vectors.json",
          PORT/"cli-replay/smoke_same_block.py",PORT/"cli-replay/replay_go_bodies.py",
          UPSTREAM/"protocol/p2p/src/convert/header.rs",UPSTREAM/"protocol/p2p/src/convert/tx.rs"]
    base.extend(SCHEMA.glob("*.proto"))
    for path,(_,names) in EXTRA.items():
        base.extend(PORT/path/(n+".blood") for n in names.split())
    base.extend(PORT/"daa-consensus-check"/"target.blood" for _ in range(1))
    for pkg,names in (("header","header hash parse"),("txcodec","tx blake2 blake3"),("merkle","tree branch")):
        base.extend(PORT/"core-workspace"/pkg/(n+".blood") for n in names.split())
    return sorted(set(base))
def prior():
    spec=importlib.util.spec_from_file_location("checkpoint",PREV/"verify_checkpoint.py")
    p=importlib.util.module_from_spec(spec);spec.loader.exec_module(p);return p
def verify_source(write=False):
    paths=provenance_paths()
    text="".join(f"{sha(p)}  {os.path.relpath(p,D)}\n" for p in paths)
    f=D/"SOURCE-SHA256.txt"
    if write:f.write_text(text)
    else:assert f.read_text()==text,"source drift"
    p=prior();previous,oracle=p.source_verify()
    dep=PORT/"peer-ibd-session/deps/block-transport/deps"
    for pkg,there,names in (("header",dep/"peer-header/deps/header-parser","header hash parse"),("txcodec",dep/"transaction-codec","tx blake2 blake3"),("merkle",dep/"merkle","tree branch")):
        for n in names.split():assert (PORT/"core-workspace"/pkg/(n+".blood")).read_bytes()==(there/(n+".blood")).read_bytes(),n
    assert (PORT/"daa-consensus-check/target.blood").read_bytes()==(PORT/"core-workspace/pow/target.blood").read_bytes()
    print(len(paths),"new source fingerprints + inherited source checks; 8 source aliases + target match exactly",flush=True)
    return p,previous,oracle
def fixtures(p,oracle,protoc):
    # Recheck capture provenance and exact protocol encodings using prior oracle.
    p.fixtures(oracle,protoc)
    c=json.loads((PREV/"fixtures/genesis-capture.json").read_text())
    frames={(x["field"],x["route"]):bytes.fromhex(x["wire_hex"]) for x in c["frames"]}
    check=runpy.run_path(str(PORT/"cli-replay/smoke_same_block.py"),run_name="offline_public_oracle")
    vectors=check["check"]()[:3]
    source=json.loads((PORT/"cli-replay/public-tn10-same-block/source.json").read_text())
    lines=["// Independently protobuf-encoded archive vectors; not captured peer traffic.","namespace kaspa.delivery",""]
    def add(name,b,kind="Vec<u8>"):lines.append(f"priv fn {name}()->{kind} {{ {list(b)} }}")
    def enc(text):return subprocess.check_output([protoc,f"-I{SCHEMA}","--encode=protowire.KaspadMessage","messages.proto"],input=text.encode("ascii"))
    q=oracle.quote
    def request(id,route,full=False):
        return enc(f"{'requestIBDBlocks' if full else 'requestBlockBodies'} {{hashes {{bytes:{q(id)}}}}} request_id:{route}")
    def header_text(h):
        text=" ".join(f"{k}:{int(h[k])}" for k in ["version","timestamp","bits","nonce","daaScore","blueScore"])
        text+=" "+" ".join(f"{k} {{bytes:{q(bytes.fromhex(h[k]))}}}" for k in ["hashMerkleRoot","acceptedIdMerkleRoot","utxoCommitment","pruningPoint"])
        work=int(h["blueWork"],16).to_bytes(24,"big").lstrip(b"\0")
        text+=f" blueWork:{q(work)}"
        runs=[]
        for level,ps in enumerate(h["parents"],1):
            hashes=ps["parentHashes"]
            if runs and runs[-1][1]==hashes:runs[-1]=(level,hashes)
            else:runs.append((level,hashes))
        for level,hashes in runs:
            text+=" parents {cumulativeLevel:"+str(level)+" "+" ".join(f"parentHashes {{bytes:{q(bytes.fromhex(x))}}}" for x in hashes)+"}"
        return text
    lines.append("priv fn actual_capture()->kaspa.checkpoint.Capture { kaspa.checkpoint.Capture {"+", ".join(f"{n}:{list(frames[k])}" for n,k in [("locator",(54,0)),("done",(43,0)),("block",(13,23)),("body",(57,24))])+"} }")
    g,root,gh,utxo,ts,bits,nonce=oracle.genesis_sources()
    add("genesis_id",gh,"[u8;32]")
    add("genesis_root",utxo)
    htxt=oracle.header_text(root,utxo,ts,bits,nonce)
    add("genesis_header",enc("blockHeaders {blockHeaders {"+htxt+"}}"))
    public=[];htexts=[];btexts=[]
    for i,(b,v) in enumerate(zip(source["blocks"],vectors)):
        h=b["header"];id=bytes.fromhex(v["hash"]);htext=header_text(h)
        htexts.append(htext)
        txtexts=[]
        for tx,pre in zip(b["transactions"],v["tx_preimages"]):
            mass=tx.get("mass") or 0
            assert oracle.pre(tx,0,mass).hex()==pre
            txtexts.append("transactions {"+oracle.transaction_text(tx,mass)+"}")
        btext=" ".join(txtexts);btexts.append(btext)
        wire=enc("blockHeaders {blockHeaders {"+htext+"}}")
        route=400+i
        add(f"header_{i}",wire);add(f"id_{i}",id,"[u8;32]")
        add(f"request_{i}",request(id,route,full=i==1))
        if i==1:body=enc("ibdBlock {header {"+htext+"} "+btext+"} response_id:"+str(route))
        else:body=enc("blockBody {"+btext+"} response_id:"+str(route))
        add(f"response_{i}",body)
        if i==1:
            add("full_alone_request",request(id,400,full=True))
            add("full_alone_response",enc("ibdBlock {header {"+htext+"} "+btext+"} response_id:400"))
        if i==2:
            add("small_alone_request",request(id,400))
            add("small_alone_response",enc("blockBody {"+btext+"} response_id:400"))
            add("small_full_request",request(id,400,full=True))
            add("small_full_response",enc("ibdBlock {header {"+htext+"} "+btext+"} response_id:400"))
        lines.append(f"priv fn time_{i}()->u64 {{ {v['now_ms']} }}")
        lines.append(f"priv fn parents_{i}()->Vec<[u8;32]> {{ {[list(bytes.fromhex(x)) for x in h['parents'][0]['parentHashes']]} }}")
        lines.append(f"priv fn canonical_size_{i}()->u64 {{ {len(bytes.fromhex(v['header_hex']))+sum(len(bytes.fromhex(t)) for t in v['tx_preimages'])} }}")
        public.append(dict(id=id.hex(),merkle=v["root"],transaction_count=len(txtexts),header_wire_bytes=len(wire),response_wire_bytes=len(body),canonical_bytes=len(bytes.fromhex(v["header_hex"]))+sum(len(bytes.fromhex(t)) for t in v["tx_preimages"]),mode="full" if i==1 else "body",route=route,observation_ms=v["now_ms"],direct_parents=h["parents"][0]["parentHashes"]))
    add("wrong_body_0",enc("blockBody {"+btexts[2]+"} response_id:400"))
    add("wrong_full_1",enc("ibdBlock {header {"+htexts[2]+"} "+btexts[2]+"} response_id:401"))
    add("late_response_0",enc("blockBody {"+btexts[0]+"} response_id:401"))
    add("multi_header",enc("blockHeaders {blockHeaders {"+htexts[0]+"} blockHeaders {"+htexts[2]+"}}"))
    # Nine explicit fixed-nonce zero-target synthetic headers, no PoW work.
    # All are independently hash-linked to genesis/previous synthetic bytes.
    synth=[];prev=gh;Z=bytes(32)
    for i in range(9):
        h=dict(version=2,hashMerkleRoot=root.hex(),acceptedIdMerkleRoot=Z.hex(),utxoCommitment=utxo.hex(),
               timestamp=ts+i+1,bits=0,nonce=i,daaScore=i,blueScore=i+1,blueWork="0",parents=[dict(parentHashes=[prev.hex()])],pruningPoint=gh.hex())
        raw=check["header"](h);id=oracle.b2(raw,b"BlockHash")
        wire=enc("blockHeaders {blockHeaders {"+header_text(h)+"}}")
        synth.append((id,wire))
        prev=id
    lines.append("priv fn synth_headers()->Vec<Vec<u8>> { "+str([list(w) for _,w in synth])+" }")
    lines.append("priv fn synth_ids()->Vec<[u8;32]> { "+str([list(i) for i,_ in synth])+" }")
    add("synthetic_body",enc("blockBody {transactions {"+oracle.transaction_text(g)+"}} response_id:400"))
    lines.append(f"priv fn synth_time()->u64 {{ {ts+100} }}")
    report=dict(scope="actual reference genesis capture + 3 public historical complete block reconstructions; no non-genesis consensus admission or live peer",reference_capture_sha256=sha(PREV/"fixtures/genesis-capture.json"),archive_source_sha256=sha(PORT/"cli-replay/public-tn10-same-block/source.json"),archive_source_url=source["source_url"],public=public,
                synthetic=[dict(id=id.hex(),scope="fixed nonce zero target non-admitted fixture") for id,_ in synth])
    return "\n".join(lines)+"\n",json.dumps(report,indent=2)+"\n"
def stage(root,p,paths):
    p.stage(root,paths)
    for f in (root/"session").glob("*.blood"):
        if f.name not in ("package.blood","session.blood"):f.unlink()
    sm=root/"session/package.blood"
    old=sm.read_text();assert old.count(" caps: [.Fs]")==1
    sm.write_text(old.replace(" caps: [.Fs]"," caps: []").replace(" test_caps: [.Fs,.Env]\n",""))
    members=json.loads((root/"workspace.blood").read_text().split("members: ",1)[1].split(", toolchain:",1)[0])
    for pkg,(dst,names) in EXTRA.items():
        target=root/dst;target.mkdir()
        for n in names.split():shutil.copyfile(PORT/pkg/(n+".blood"),target/(n+".blood"))
        manifest=target/"package.blood"
        t=manifest.read_text()
        if pkg in ("block-admission-pipeline","block-admission-queue"):t=t.split("  test_deps:",1)[0]+"}\n"
        if pkg=="contextual-header-validation":t="\n".join(x for x in t.splitlines() if "test_deps:" not in x)+"\n"
        if pkg=="reachability":t=t.replace('  toolchain: "0.0.22"\n','')
        if pkg=="daa-consensus-check":t=t.replace("    caps: []","    caps: []\n    deps: [Dep {name:\"kaspa_pow\"}]",1)
        if pkg in ("core-workspace/body","block-body-validation"):
            t=t.replace('"kaspa_txcodec"','"blood_kaspa_tx_hash_lab"')
        manifest.write_text(t);members.append(dst)
    shutil.copytree(D/"driver",root/"driver",ignore=shutil.ignore_patterns(".blood","__pycache__"));members.append("driver")
    (root/"workspace.blood").write_text("Workspace { members: "+json.dumps(sorted(set(members)))+', toolchain: "0.0.22" }\n')
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--blood",type=Path,required=True)
    a.add_argument("--protoc",default=shutil.which("protoc") or shutil.which("vtkprotoc-pv5.13"))
    a.add_argument("--write-fixtures",action="store_true")
    a.add_argument("--native",action="store_true")
    a.add_argument("--check-only",action="store_true")
    args=a.parse_args()
    p,previous,oracle=verify_source(args.write_fixtures)
    text,manifest=fixtures(p,oracle,str(Path(args.protoc).resolve(strict=True)))
    for filename,s in (("driver/vectors.blood",text),("FIXTURES.json",manifest)):
        f=D/filename
        if args.write_fixtures:f.write_text(s)
        else:assert f.read_text()==s,filename
    print("Independent verified three archived headers + 22 complete transactions; 9 zero-target fixed-nonce synthetic vectors",flush=True)
    compiler=str(args.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    with tempfile.TemporaryDirectory(prefix="block-delivery-") as tmp:
        root=Path(tmp)/"ws";root.mkdir();stage(root,p,previous)
        cmd=[compiler,"--db",str(Path(tmp)/"db")]
        tasks=[["check","driver"],["lint","driver"]]
        if not args.check_only:tasks.append(["test","driver","--engine","vm","--timeout","120","-k","pure"])
        if args.native:tasks.append(["test","driver","--engine","native","--timeout","120"])
        for task in tasks:subprocess.run(cmd+task,env=env,cwd=root,check=True,timeout=480)
if __name__=="__main__":main()
