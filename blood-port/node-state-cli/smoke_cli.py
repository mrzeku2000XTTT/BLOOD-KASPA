#!/usr/bin/env python3
"""Actual fresh-process native Blood CLI smoke with independent exact byte
vectors. Only generated private TempDir; no user's files nor network."""
import hashlib, json, os, pathlib, struct, subprocess, sys, tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
V=json.loads((HERE/'smoke-vectors.json').read_text())
PIN=V['intent_digest']
BIN=Path(sys.argv[1]).resolve()
NAMES=['blood-state-lab-v1.snapshot','blood-state-lab-v1.wal','blood-state-lab-v1.intent']
N=0

def call(path,*args,ok=True):
    global N
    r=subprocess.run([str(BIN),*args],cwd=path,capture_output=True,text=True,timeout=150)
    if ok:
        assert r.returncode==0,(args,r.returncode,r.stdout,r.stderr)
        assert r.stderr=='',(args,r.stderr)
    else:
        assert r.returncode!=0 and r.stderr,(args,r.returncode,r.stdout,r.stderr)
        assert not r.stdout,(args,r.stdout)
    N+=1
    return r.stdout

def files(path):
    return tuple((path/n).read_bytes() for n in NAMES)

def absent(path):
    return all(not (path/n).exists() and not (path/n).is_symlink() for n in NAMES)

def expected(label):
    data=bytes.fromhex(V[label+'_status'])
    assert data[:12]==b'BRSERVICE01\x01'
    rev,=struct.unpack_from('<Q',data,12)
    cp=data[20:52];root=data[52:84];receipt=data[84:116];img=data[116:148]
    count,marker_len=struct.unpack_from('<QQ',data,148)
    assert len(data)==164+marker_len
    return dict(mode='offline-public-fixture-lab',evidenceScope='OfflineClaimOnly',
        native=True,fullAdmission=False,networkSupported=False,synced=False,revision=rev,
        checkpoint=cp.hex(),root=root.hex(),receiptDigest=receipt.hex(),snapshotDigest=img.hex(),
        utxoRecords=count,intentDigest=PIN,statusHex=data.hex())

def run_state(path,label,*args):
    state=json.loads(call(path,'--offline-lab',*args))
    assert state==expected(label),(args,state)
    return state

def test(path):
    assert absent(path)
    assert 'PUBLIC FIXTURE ONLY' in call(path,'--help')
    assert 'Blood 0.0.22' in call(path,'--version')
    assert call(path,'--fixture-pin').strip()==PIN
    for args in [(),('--mainnet',),('--testnet','--netsuffix=10'),('init',),
          ('--offline-lab','init','arbitrary-path'),('--offline-lab','replay','wrong'),
          ('--offline-lab','inverse',PIN),('--offline-lab','status','initial')]:
        call(path,*args,ok=False)
        assert absent(path)
    run_state(path,'initial','init')
    before=files(path)
    assert before[0].hex()==V['initial_snapshot']
    assert before[2].hex()==V['request']
    assert hashlib.blake2b(before[2],key=b'BloodReplayIntentV1',digest_size=32).hexdigest()==PIN
    assert len(before[1])==24
    run_state(path,'initial','status','initial')
    for args in [('init',),('status','replayed'),('replay','0'*64),('inverse',PIN),
                 ('inverse',PIN,'--authorize-inverse')]:
        call(path,'--offline-lab',*args,ok=False)
        assert files(path)==before
    # Tamper only the test's disposable retained fixture, preserve the two
    # state files, then restore test fixture using known vector (not CLI repair).
    bad=bytearray(before[2]);bad[-1]^=1
    (path/NAMES[2]).write_bytes(bad)
    corrupt=files(path)
    call(path,'--offline-lab','replay',PIN,ok=False)
    assert files(path)==corrupt
    (path/NAMES[2]).write_bytes(before[2])
    run_state(path,'final','replay',PIN)
    after=files(path)
    # WAL frame format physically stores encoded nibbles; actual binary's
    # independent status commits to full recovered canonical final snapshot.
    assert after[0]==before[0] and after[2]==before[2] and len(after[1])>24
    run_state(path,'final','status','replayed')
    run_state(path,'final','replay',PIN)
    assert files(path)==after
    call(path,'--offline-lab','status','initial',ok=False);assert files(path)==after
    call(path,'--offline-lab','inverse',PIN,ok=False);assert files(path)==after
    run_state(path,'inverse','inverse',PIN,'--authorize-inverse')
    inverse=files(path)
    assert len(inverse[1])>len(after[1])
    run_state(path,'inverse','status','reverted')
    run_state(path,'inverse','inverse',PIN,'--authorize-inverse')
    assert files(path)==inverse
    call(path,'--offline-lab','replay',PIN,ok=False)
    assert files(path)==inverse
    # Actual incomplete physical WAL suffix: status and replay refuse, bytes
    # unchanged. No automatic truncation or recovery in CLI.
    (path/NAMES[1]).write_bytes(inverse[1][:-1])
    incomplete=files(path)
    call(path,'--offline-lab','status','reverted',ok=False)
    call(path,'--offline-lab','replay',PIN,ok=False)
    assert files(path)==incomplete
    return before,after

def main():
    parent=os.environ.get('TMPDIR',str(HERE.parent.parent.parent))
    with tempfile.TemporaryDirectory(prefix='blood-node-cli-smoke-',dir=parent) as tmp:
        root=Path(tmp);lab=root/'fresh';lab.mkdir()
        before,after=test(lab)
        # Existing regular file and link never overwritten during setup,
        # fixed names and no arbitrary caller-selected path parameters.
        guarded=root/'guarded';guarded.mkdir();sentinel=(guarded/NAMES[0]);sentinel.write_bytes(b'unrelated')
        call(guarded,'--offline-lab','init',ok=False)
        assert sentinel.read_bytes()==b'unrelated'
        assert all(not (guarded/n).exists() for n in NAMES[1:])
        links=root/'links';links.mkdir();outside=root/'untouched';outside.write_bytes(b'outside')
        (links/NAMES[0]).symlink_to(outside)
        call(links,'--offline-lab','init',ok=False)
        assert outside.read_bytes()==b'outside' and (links/NAMES[0]).is_symlink()
        assert all(not (links/n).exists() for n in NAMES[1:])
        # Valid same-byte intent symlink still refuses no-follow read.
        sym=root/'intent-link';sym.mkdir()
        (sym/NAMES[0]).write_bytes(after[0]);(sym/NAMES[1]).write_bytes(after[1])
        target=root/'fixture-intent';target.write_bytes(before[2])
        (sym/NAMES[2]).symlink_to(target)
        call(sym,'--offline-lab','status','replayed',ok=False)
        call(sym,'--offline-lab','replay',PIN,ok=False)
        assert target.read_bytes()==before[2] and (sym/NAMES[1]).read_bytes()==after[1]
    print(f'PASS: {N} separate native CLI subprocess checks, pinned public fixture, exact independent statuses and file preservation')
if __name__=='__main__': main()
