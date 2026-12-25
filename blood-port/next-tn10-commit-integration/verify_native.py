"""Exercise actual native committed-preparation refusal with captured TN10
body/source plus separate deterministic genesis projection and journal."""
import argparse,hashlib,json,subprocess,zlib
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def le(n,w=8):return n.to_bytes(w,'little')
def pair(g):
    z=bytes(8);rows={b'\x14'+z:g,b'\x15'+g:z,b'\x16':z,b'\x1c\x01':b'KB10COMMITREVIEW'+g}
    im=b'KBP10DB!'+b'\x01'+le(0)+le(len(rows),4)
    for k,v in sorted(rows.items()):im+=le(len(k),2)+le(len(v),4)+k+v
    crc=zlib.crc32(im)
    cp=im+le(crc,4)
    wal=b'KBPWAL01'+le(0)+le(crc,4);wal+=le(zlib.crc32(wal),4)
    return cp,wal
def run(exe,src,w):
    w.mkdir();f=w/'inputs';f.mkdir()
    subprocess.run(['python3','-B',str(src/'blood-port/tn10-native-acquisition-node/generate.py'),'--check','--emit',str(f)],check=True)
    manifest=json.loads((f/'manifest.json').read_text());g,t=manifest['configured_genesis'],manifest['target']
    cp,wal=pair(bytes.fromhex(g));cpfile=w/'review.cp';wfile=w/'review.wal';cpfile.write_bytes(cp);wfile.write_bytes(wal)
    roster=f/'initial.roster';rp=manifest['files'][roster.name]['sha256'];prefix=w/'node'
    # Original independent canonical header and body evidence, not native JSON.
    vp=src/'blood-port/cli-replay/public-tn10-same-block/vectors.json'
    assert sha(vp.read_bytes())==manifest['vector_projection_sha256']
    hdr=bytes.fromhex(next(v for v in json.loads(vp.read_bytes()) if v['hash']==t)['header_hex'])
    assert hashlib.blake2b(hdr,key=b'BlockHash',digest_size=32).hexdigest()==t
    levels=int.from_bytes(hdr[2:10],'little');pos=10
    for _ in range(levels):n=int.from_bytes(hdr[pos:pos+8],'little');pos+=8+32*n
    merkle=hdr[pos:pos+32].hex();utxo=hdr[pos+64:pos+96].hex()
    body=f/'body8.bin';raw=body.read_bytes();assert raw[:8]==b'KBNBODY1'
    n=int.from_bytes(raw[8:10],'little');pos=10;bv=b'BTN10BODY1'+bytes.fromhex(t)+le(n)
    for _ in range(n):ln=int.from_bytes(raw[pos:pos+4],'little');pos+=4;bv+=le(ln)+raw[pos:pos+ln];pos+=ln
    assert pos==len(raw)
    calls=[];unchanged=0
    def files():return {str(p.relative_to(w)):sha(p.read_bytes())for p in w.rglob('*')if p.is_file()}
    def cli(*args,expect=0):
        p=subprocess.run([str(exe),'--offline-acquire',str(prefix),str(roster),rp,*map(str,args)],text=True,capture_output=True,timeout=180)
        assert p.returncode==expect,(args,p.returncode,p.stdout,p.stderr)
        calls.append([args[0],expect]);return json.loads(p.stdout) if expect==0 else p
    def attempt(receipt=None,expected=None,pins=None,im=None,wa=None,id=None):
        nonlocal unchanged
        if pins is None:
            pins=('00'*32,)*3 if receipt is None else (receipt['progress']['generationDigest'],receipt['progress']['catalogDigest'],receipt['lifecycleDigest'])
        before=files()
        result=cli('commit-prepare',t if id is None else id,*pins,cpfile if im is None else im,wfile if wa is None else wa,expect=2 if expected else 0)
        assert files()==before
        unchanged+=1
        if expected:
            assert not result.stdout and expected in result.stderr,(expected,result.stderr)
        else:
            assert result['candidate']==t and result['genesis']==g and result['declaredRoot']==utxo and result['bodyRoot']==merkle
            assert (result['generation'],result['catalog'],result['lifecycle'])==pins
            assert result['revision']==0 and result['imagePin']==sha(cp) and result['walPin']==sha(wal)
            assert result['planIssued'] is False and result['stateWritten'] is False
            for barrier in ('AuthenticatedPredecessorStatus','AdoptedProcessingPruning','AuthenticatedDaaWindow',
                            'AuthenticatedMedianWindow','RootAuthenticatedAcceptedPastUtxos','CompleteAcceptedMergeSources',
                            'ContextualTransactionRules','AuthenticatedParentSequenceLanes','RecomputedBodyStateCommitments',
                            'DurableCurrentTn10Authority'):
                assert barrier in result['writeBarriers'],barrier
        return result
    cli('init')
    attempt(expected='Candidate')
    seed=cli('seed',manifest['source_pins']['initial8'],t,1,400)
    a=attempt(seed)
    assert a['blocker']=='MissingBody' and not a['bodyIsolated'] and a['bodyDigest'] is None
    acquired=cli('body',t,body,manifest['files'][body.name]['sha256'])
    attempt(seed,expected='Generation')
    b=attempt(acquired)
    assert b['blocker'] in ('MissingSelected','MissingParent','CurrentAuthority')
    assert b['bodyIsolated'] and b['bodyDigest']==sha(bv) and not b['selectedAuthenticated']
    assert b==attempt(acquired)
    bad=w/'wrong.cp';altered=bytearray(cp);altered[-1]^=1;bad.write_bytes(altered)
    attempt(acquired,expected='Snapshot',im=bad)
    badwal=w/'wrong.wal';altered=bytearray(wal);altered[0]^=1;badwal.write_bytes(altered)
    attempt(acquired,expected='Journal',wa=badwal)
    attempt(acquired,expected='Candidate',id='ff'*32)
    assert b==attempt(acquired)
    return {'scope':'Actual native TN10 recovered candidate authority plus deterministic offline genesis staging pair; no state mutation',
            'candidate':t,'header_body_missing':a,'body_isolated_refusal':b,'native_processes':len(calls),
            'unchanged_snapshot_checks':unchanged,'calls':calls,'source_manifest':manifest['vector_projection_sha256']}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('exe',type=Path);p.add_argument('src',type=Path);p.add_argument('work',type=Path);p.add_argument('receipt',type=Path);a=p.parse_args()
    r=run(a.exe,a.src,a.work);a.receipt.write_text(json.dumps(r,indent=2)+'\n');print(r['native_processes'],'real process checks;',r['unchanged_snapshot_checks'],'byte-identical before/after files')
