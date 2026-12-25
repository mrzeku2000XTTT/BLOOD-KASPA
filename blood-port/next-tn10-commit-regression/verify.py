#!/usr/bin/env python3
"""Cross-check standalone and joined native review on the *same* genuine
immutable capture24 generation. Attempt two structurally valid foreign
genesis/UTXO projection pairs. No native writes or new build."""
import argparse,gzip,hashlib,json,shutil,subprocess,tempfile,zlib
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(p,want):
    b=p.read_bytes();assert sha(b)==want,(p,sha(b),want);return b
def le(n,w=8):return int(n).to_bytes(w,'little')
def state(path):return {str(x.relative_to(path)):sha(x.read_bytes()) for x in path.rglob('*') if x.is_file()}
def exact_header(h):
    b=le(h['version'],2)+le(len(h['parents']))
    for level in h['parents']:
        p=level['parentHashes'];b+=le(len(p))+b''.join(bytes.fromhex(x) for x in p)
    b+=b''.join(bytes.fromhex(h[x]) for x in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
    b+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
    work=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0')
    return b+le(len(work))+work+bytes.fromhex(h['pruningPoint'])
def body_digest(id,body):return sha(b'BTN10BODY1'+bytes.fromhex(id)+le(len(body))+b''.join(le(len(t))+t for t in body))
def metadata(id):
    h=bytes.fromhex(id);z=bytes(8)
    return {b'\x14'+z:h,b'\x15'+h:z,b'\x16':z,b'\x1c\x01':b'KB10COMMITREVIEW'+h}
def pair(rows):
    # Identical outer canonical image and WAL framing to existing lab format.
    # The supplied rows are *not* presumed to be authenticated state.
    im=b'KBP10DB!'+b'\x01'+le(0)+le(len(rows),4)
    for k,v in sorted(rows.items()):im+=le(len(k),2)+le(len(v),4)+k+v
    crc=zlib.crc32(im);cp=im+le(crc,4)
    wal=b'KBPWAL01'+le(0)+le(crc,4);wal+=le(zlib.crc32(wal),4)
    assert int.from_bytes(cp[-4:],'little')==zlib.crc32(cp[:-4])
    assert int.from_bytes(wal[-8:-4],'little')==zlib.crc32(cp[:-4])
    assert int.from_bytes(wal[-4:],'little')==zlib.crc32(wal[:-4])
    return cp,wal
def wrong_row(h,txid,raw):
    # Actual *candidate's own body* coinbase, first output. Body isolation
    # does not make this output a valid predecessor/accepted-past UTXO.
    assert raw[:2]==b'\x01\x00' and raw[2:10]==bytes(8) and int.from_bytes(raw[10:18],'little')>0
    amount=int.from_bytes(raw[18:26],'little');version=int.from_bytes(raw[26:28],'little')
    n=int.from_bytes(raw[28:36],'little');assert n<=8192 and 36+n<len(raw) and raw[36+n]==0
    script=raw[36:36+n];score=int(h['daaScore'])
    # A deliberately non-authoritative value with valid post-Toccata
    # standalone layout (coinbase=true, covenant=None).
    key=b'\x1b'+bytes.fromhex(txid)+b'\0'
    val=le(amount)+le(version,2)+le(n)+script+le(score)+b'\x01\x00'
    mu=bytes.fromhex(txid)+le(0,4)+le(score)+le(amount)+b'\x01'+le(version,2)+le(n)+script
    assert len(key)==34 and len(val)>=28
    return key,val,mu
def run(exe,source,capture):
    b=source/'blood-port'
    mpath=b/'tn10-public-capture24-adapter/fixture-manifest.json'
    manifest=json.loads(pin(mpath,'124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47'))
    receipt=json.loads((capture/'receipt.json').read_text())
    assert receipt['source_manifest_sha256']==sha(mpath.read_bytes())
    expected=receipt['files']
    assert {x.name:sha(x.read_bytes()) for x in capture.glob('node-*') if x.is_file()}==expected
    roster=capture/'split'/'consumer'/'expanded24.roster';rp=manifest['files']['expanded24.roster']['sha256'];pin(roster,rp)
    headers=json.loads(gzip.decompress(pin(b/'tn10-header-bundle-context/public-header-bundle.json.gz',manifest['header_projection_sha256'])))['rows']
    bodies=json.loads(pin(b/'tn10-transaction-evidence/public-body-source.json','14ee3f2d5d64ebdab0d2a10c1ffc2b38e3eadcb6f1ed9f41e0c1b26e63cf3801'))['exact_bodies']
    headers={x['id']:x['header'] for x in headers};bodies={x['id']:x for x in bodies}
    targets=[p for p in manifest['pairs'] if p['input_refs']]
    assert [p['input_refs'] for p in targets]==[102,48]
    gen=receipt['final']['native']['genesis'];assert gen=='f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370'
    life=receipt['final']['native']['lifecycleDigest']
    progress=receipt['final']['native']['progress']
    g=progress['generationDigest'];cat=progress['catalogDigest']
    assert g==manifest['generations'][-1]['generation'] and cat==manifest['generations'][-1]['catalog']
    # Reuse the previously independently verified MuHash oracle's pure
    # function definitions only, not its fixture-generation/writing code.
    oracle=b/'utxo-commitment/generate_fixtures.py'
    raw=pin(oracle,'ac8ea26364ddb0679ee5fe58088dfe58ec9f4e539d21d844db8fd56310a61afa').decode()
    scope={'__file__':str(oracle)}
    exec(compile(raw.split('rust=RUST.read_text()')[0],str(oracle),'exec'),scope)
    empty=scope['finalize']().hex()
    assert empty=='544eb3142c000f0ad2c76ac41f4222abbababed830eeafee4b6dc56b52d5cac0'
    by={}
    for p in targets:
        id=p['id'];h=headers[id];body=bodies[id]
        assert hashlib.blake2b(exact_header(h),key=b'BlockHash',digest_size=32).hexdigest()==id
        rawtx=[bytes.fromhex(x) for x in body['preimages']]
        assert [hashlib.blake2b(x,key=b'TransactionHash',digest_size=32).hexdigest() for x in rawtx]==p['full_hashes']
        assert body['transaction_ids']==p['tx_ids'] and p['body_root']==h['hashMerkleRoot']
        by[id]={'header':h,'body_digest':body_digest(id,rawtx),'coinbase':rawtx[0],'txid':p['tx_ids'][0]}
    ids=[p['id'] for p in targets];a,bid=ids
    assert by[a]['header']['utxoCommitment']!=by[bid]['header']['utxoCommitment']
    key,value,rawmu=wrong_row(by[a]['header'],by[a]['txid'],by[a]['coinbase'])
    invalid_root=scope['finalize']([rawmu]).hex()
    assert invalid_root not in [empty]+[by[x]['header']['utxoCommitment'] for x in ids]
    rows=metadata(gen)
    original_cp,original_wal=pair(rows)
    assert sha(original_cp)=='3b2169a0b13e81d7cfcce9b4cc27a8dc8c3f5c92dbcdd062f751de11fbd44192'
    assert sha(original_wal)=='08c894aa96b011aa5893bca5e0a221c2a08d1daca1ffdade9a11c7f23cdab9f1'
    foreign_cp,foreign_wal=pair(rows|{key:value})
    cross_cp,cross_wal=pair(metadata(bid))
    with tempfile.TemporaryDirectory(prefix='tn10-commit-regression-') as tmp:
        w=Path(tmp)
        for x in capture.glob('node-*'):
            if x.is_file():shutil.copyfile(x,w/x.name)
        assert state(w)==expected
        def materialize(name,cp,wal):
            p=w/(name+'.cp');q=w/(name+'.wal');p.write_bytes(cp);q.write_bytes(wal);return p,q
        good=materialize('review-genesis',original_cp,original_wal)
        polluted=materialize('foreign-coinbase',foreign_cp,foreign_wal)
        crossed=materialize('foreign-tip',cross_cp,cross_wal)
        frozen=state(w);checks=[]
        def run(*args,refusal=None):
            z=subprocess.run([str(exe),'--offline-acquire',str(w/'node'),str(roster),rp,*map(str,args)],capture_output=True,text=True,timeout=420)
            assert state(w)==frozen,'mutated review files'
            checks.append(dict(command=args[0],candidate=args[1],expected=refusal or 'report-only',status=z.returncode))
            if refusal:
                assert z.returncode==2 and not z.stdout and refusal in z.stderr,(args,z.stdout,z.stderr)
                return
            assert z.returncode==0,(args,z.stdout,z.stderr)
            return json.loads(z.stdout)
        joint={}
        for id in ids:
            r=run('tx-commit-review',id)
            p=run('commit-prepare',id,g,cat,life,*good)
            h=by[id]['header'];bd=by[id]['body_digest']
            assert r['candidate']==p['candidate']==id
            assert r['requiredRoot']==p['declaredRoot']==h['utxoCommitment'] and p['bodyRoot']==h['hashMerkleRoot']
            assert r['bodyDigest']==p['bodyDigest']==bd
            assert (r['generation'],r['catalogue'],r['lifecycle'])==(p['generation'],p['catalog'],p['lifecycle'])==(g,cat,life)
            assert (r['projectionImagePin'],r['projectionWalPin'])==(p['imagePin'],p['walPin'])==(sha(original_cp),sha(original_wal))
            assert r['localGenesisRoot']==p['genesisRoot']==empty and r['projectionRevision']==p['revision']==0
            assert r['blocker']==p['blocker'] and r['blocker'] in ('MissingSelected','MissingParent','CurrentAuthority')
            assert r['planIssued'] is False and p['planIssued'] is False and r['stateWritten'] is False and p['stateWritten'] is False
            assert not r['authenticatedAcceptedPast'] and not r['contextualRulesComplete']
            joint[id]=r
        assert joint[a]['unresolvedPin']!=joint[bid]['unresolvedPin']
        # Valid CRCs and anchored WAL; NOT corrupted files, forged history or stale markers.
        # The candidate's own output, even for that candidate, cannot become accepted-past.
        run('commit-prepare',a,g,cat,life,*polluted,refusal='Commit preparation refused: Snapshot')
        # Neither can it cross into another real captured body's result.
        run('commit-prepare',bid,g,cat,life,*polluted,refusal='Commit preparation refused: Snapshot')
        # A fresh physical image with wrong candidate-labelled selected tip also refuses.
        run('commit-prepare',a,g,cat,life,*crossed,refusal='Commit preparation refused: Snapshot')
        # The joint command has no caller-provided current root override.
        run('tx-commit-review',a,by[bid]['header']['utxoCommitment'],refusal='Unexpected tx-commit-review arguments')
        for id in ids:assert run('tx-commit-review',id)==joint[id]
        assert {x.name:sha(x.read_bytes()) for x in capture.glob('node-*') if x.is_file()}==expected
    return dict(scope='Current read-only joined/standalone regression on private copy of real captured TN10 store; structurally valid but authority-invalid lab projection pairs',
        binary_sha256=sha(exe.read_bytes()),capture_source_manifest=receipt['source_manifest_sha256'],
        copied_native_files=len(expected),attempts=len(checks),unchanged_snapshots=len(checks),checks=checks,
        generation=g,catalog=cat,lifecycle=life,genesis_root=empty,
        candidates=[dict(id=id,actual_declared_utxo=by[id]['header']['utxoCommitment'],actual_body_root=by[id]['header']['hashMerkleRoot'],
                         actual_body_digest=by[id]['body_digest'],joint_pin=joint[id]['unresolvedPin'],blocker=joint[id]['blocker'])for id in ids],
        polluted_projection_sha=sha(foreign_cp),polluted_wal_sha=sha(foreign_wal),
        polluted_hypothetical_single_row_muhash=invalid_root,foreign_tip_projection_sha=sha(cross_cp),foreign_tip_wal_sha=sha(cross_wal),
        state_written=False,plan_issued=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('source',type=Path);p.add_argument('capture',type=Path);p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
    r=run(a.binary,a.source,a.capture);a.receipt.write_text(json.dumps(r,indent=2)+'\n');print(r['attempts'],'native checks;',r['unchanged_snapshots'],'unchanged review snapshots')
