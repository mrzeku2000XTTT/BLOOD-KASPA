#!/usr/bin/env python3
"""Offline combined-checkpoint + actual verified frontier scheduler integration."""
import argparse,hashlib,json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
D=Path(__file__).resolve().parent
PORT=D.parent
S=PORT/"tn10-frontier-scheduler"
C=PORT/"node-p2p-rpc-checkpoint-loopback"
CK=PORT/"peer-sync-checkpoint"
sys.dont_write_bytecode=True
NAMES=["utxo-state","utxo-commitment","block-work","sequence-commit",
 "peer-block-body-transport/body","peer-block-body-transport/deps/transaction-codec",
 "peer-block-body-transport/deps/merkle","peer-block-body-transport/deps/peer-header/transport",
 "peer-block-body-transport/deps/peer-header/deps/header-parser","coinbase-reward","genesis-bootstrap",
 "tn10-header-bundle-context","pruning-proof-authentication","tn10-window-history-bootstrap",
 "peer-sync-messages","peer-message-stream/deps/grpc-record"]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def production(name):
    return [p for p in sorted((PORT/name).glob("*.blood")) if not p.name.endswith("_tests.blood") and p.name not in ("tests.blood","fixtures.blood","protoc_vectors.blood")]
def source_checks(write=False):
    for line in (C/"PACKAGE-SHA256.txt").read_text().splitlines():
        digest,rel=line.split("  ");assert sha(C/rel)==digest
    paths=[C/"PACKAGE-SHA256.txt",C/"VERIFICATION.json",C/"FIXTURES.json",S/"scheduler.blood",S/"package.blood",
           S/"native_full_tests.blood",S/"oracle_tests.blood",S/"source-receipt.json",S/"verification.log",S/"run_tests.py",
           CK/"session/session.blood",CK/"session/package.blood",PORT/"peer-ibd-session/session/session.blood",
           PORT/"peer-message-stream/stream/envelope.blood"]
    for n in NAMES:paths.extend(production(n))
    text="".join(f"{sha(p)}  {os.path.relpath(p,D)}\n" for p in sorted(set(paths)))
    if write:(D/"SOURCE-SHA256.txt").write_text(text)
    else:assert (D/"SOURCE-SHA256.txt").read_text()==text
    print(f"{len(set(paths))} exact production and proof source fingerprints verified",flush=True)
    return len(set(paths))
def build_vectors(write=False):
    combined=json.loads((C/"VERIFICATION.json").read_text())
    src=json.loads((C/"FIXTURES.json").read_text())
    rec=combined["cases"][0]
    assert rec["protocol"]==11 and rec["mode"]=="valid" and rec["combined_rc"]==0 and rec["shared_checkpoint_in_memory"]
    assert rec["reference_shutdown_rc"]==0 and all(rec["reference_log_evidence"].values())
    assert combined["isolation"]["interfaces"]==["lo"] and combined["isolation"]["isolation_reverified_after_children"]
    frames={(x["field"],x["route"]):bytes.fromhex(x["wire_hex"]) for x in rec["actual_capture"]}
    assert list(frames)==[(54,0),(43,0),(13,23),(57,24)]
    for x in src["expected_frames"]:
        raw=frames[x["field"],x["route"]];assert raw.hex()==x["wire_hex"] and hashlib.sha256(raw).hexdigest()==x["sha256"]
    receipt=json.loads((S/"source-receipt.json").read_text())
    lines=["namespace kaspa.checkpoint_frontier",""]
    lines.append("priv fn actual_combined_capture()->kaspa.checkpoint.Capture { kaspa.checkpoint.Capture {"+", ".join(f"{n}:{list(frames[k])}" for n,k in [("locator",(54,0)),("done",(43,0)),("block",(13,23)),("body",(57,24))])+"} }")
    lines.append("priv fn expected_genesis()->Vec<u8> { "+str(list(bytes.fromhex(src["genesis"])))+" }")
    for scenario in ("pair_full","full_plan"):
        v=receipt["scenarios"][scenario]
        print(scenario, v["summary"],flush=True)
        env=[list(bytes.fromhex(x["envelope"])) for x in v["batches"]]
        lines.append(f"priv fn {scenario}_wire()->Vec<Vec<u8>> {{ {env} }}")
    lines.append("priv fn pair_pin()->Vec<u8> { "+str(list(bytes.fromhex(receipt["pair_pin"])))+" }")
    lines.append("priv fn full_pin()->Vec<u8> { "+str(list(bytes.fromhex(receipt["full_pin"])))+" }")
    data="\n".join(lines)+"\n"
    manifest=dict(scope="actual combined genesis receipt independently reverified; separately authenticated archive bundle proof; offline request plan only",combined_capture_sha256=sha(C/"VERIFICATION.json"),scheduler_receipt_sha256=sha(S/"source-receipt.json"),
        actual_genesis=src["genesis"],pair_plan=receipt["scenarios"]["pair_full"]["summary"],full_plan=receipt["scenarios"]["full_plan"]["summary"],
        full_plan_digest=receipt["scenarios"]["full_plan"]["digest"],pair_pin=receipt["pair_pin"],full_pin=receipt["full_pin"],wire_plan=receipt["scenarios"]["full_plan"]["batches"])
    for f,t in ((D/"adapter/vectors.blood",data),(D/"FIXTURES.json",json.dumps(manifest,indent=2)+"\n")):
        if write:f.write_text(t)
        else:assert f.read_text()==t
def stage(dst,native):
    members=[]
    for name in NAMES:
        sub=dst/name;sub.mkdir(parents=True);members.append(name)
        for f in production(name):shutil.copyfile(f,sub/f.name)
    hp=NAMES[8]
    for name,files in [("tn10-header-bundle-context",{"header":hp,"hash":hp,"parse":hp,"work":"block-work"}),
                    ("pruning-proof-authentication",{"header":hp,"work":"block-work","target":"tn10-header-bundle-context","daa":"tn10-header-bundle-context","candidate":"tn10-header-bundle-context","check":"tn10-header-bundle-context","pow":"tn10-header-bundle-context"})]:
        ds=set()
        for stem,source in files.items():
            orig=dst/name/(stem+".blood");other=dst/source/(stem+".blood")
            assert orig.read_bytes()==other.read_bytes(),(orig,other);orig.unlink();ds.add(source)
        p=dst/name/"package.blood";s=p.read_text()
        names={"block-work":"kaspa_block_work",hp:"kaspa_header_parser","tn10-header-bundle-context":"kaspa_tn10_header_bundle_context"}
        p.write_text(s[:s.rfind("}")]+ " deps:["+",".join('Dep {name:"'+names[k]+'"}' for k in sorted(ds))+"]\n}\n")
    p=dst/"sequence-commit/package.blood";s=p.read_text();assert s.count('  toolchain: "0.0.22"\n')==1;p.write_text(s.replace('  toolchain: "0.0.22"\n',''))
    def folder(n):p=dst/n;p.mkdir();members.append(n);return p
    env=folder("envelope")
    shutil.copyfile(PORT/"peer-message-stream/stream/envelope.blood",env/"envelope.blood")
    (env/"package.blood").write_text('Package {name:"kaspa_peer_message_stream", src:".", caps:[], deps:[Dep {name:"kaspa_grpc_record"}]}\n')
    sched=folder("scheduler")
    for n in ("package.blood","scheduler.blood"):shutil.copyfile(S/n,sched/n)
    ibd=folder("ibd");shutil.copyfile(PORT/"peer-ibd-session/session/session.blood",ibd/"session.blood")
    (ibd/"package.blood").write_text('Package {name:"kaspa_peer_ibd_session", src:".", caps:[], deps:[Dep {name:"kaspa_peer_block_body_transport"},Dep {name:"kaspa_peer_header_transport"}]}\n')
    sp=folder("checkpoint");shutil.copyfile(CK/"session/session.blood",sp/"session.blood")
    text=(CK/"session/package.blood").read_text()
    (sp/"package.blood").write_text(text.replace(" caps: [.Fs]"," caps: []").replace(" test_caps: [.Fs,.Env]\n",""))
    ad=folder("adapter")
    for f in (D/"adapter").glob("*.blood"):
        if not native and f.name=="native_full_tests.blood":continue
        shutil.copyfile(f,ad/f.name)
    # Copy independently generated large fixture functions byte-for-byte,
    # changing only the namespace and excluding original test declarations.
    prior=(S/"oracle_tests.blood").read_text()
    helpers=prior.split("fn append64",1)[0].replace("namespace kaspa.tn10_frontier","namespace kaspa.checkpoint_frontier",1)
    pair="fn actual_pair"+prior.split("fn actual_pair",1)[1].split('test "',1)[0]
    (ad/"pair_source_fixture.blood").write_text(helpers+pair)
    if native:
        full=(S/"native_full_tests.blood").read_text().split('test "',1)[0].replace("namespace kaspa.tn10_frontier","namespace kaspa.checkpoint_frontier",1)
        (ad/"full_source_fixture.blood").write_text(full)
    (dst/"workspace.blood").write_text("Workspace {members: "+json.dumps(members)+', toolchain: "0.0.22" }\n')
def main():
    a=argparse.ArgumentParser();a.add_argument("--blood",type=Path,required=True);a.add_argument("--write-fixtures",action="store_true");a.add_argument("--native",action="store_true");a.add_argument("--check-only",action="store_true")
    x=a.parse_args();source_checks(x.write_fixtures);build_vectors(x.write_fixtures)
    comp=str(x.blood.resolve(strict=True));env=dict(os.environ,BLOOD_OFFLINE="1",BLOOD_NO_VERDICT_CACHE="1",PYTHONDONTWRITEBYTECODE="1")
    for engine in (["vm","native"] if x.native else ["vm"]):
        with tempfile.TemporaryDirectory(prefix="checkpoint-frontier-") as tmp:
            b=Path(tmp);root=b/"ws";root.mkdir();stage(root,engine=="native")
            cmd=[comp,"--db",str(b/"db")]
            steps=[["check","adapter"],["lint","adapter"]]
            if not x.check_only:steps.append(["test","adapter","--engine",engine,"--timeout","180"])
            for task in steps:subprocess.run(cmd+task,cwd=root,env=env,check=True,timeout=480)
if __name__=="__main__":main()
