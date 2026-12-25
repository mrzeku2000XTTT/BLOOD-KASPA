#!/usr/bin/env python3
"""Real native lifecycle migration of previously captured max64 candidate
store, actual SIGKILL at candidate-ahead boundary, exact restart and original
body additions. Never mutate original offline capture store or contact peers.
"""
import argparse,hashlib,json,os,signal,stat,subprocess,sys,time,shutil
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,w:int(n).to_bytes(w,'little')
p=argparse.ArgumentParser();p.add_argument('binary',type=Path);p.add_argument('source_prefix',type=Path);p.add_argument('source_roster',type=Path);p.add_argument('workspace',type=Path);o=p.parse_args()
binary=o.binary.resolve();src=o.source_prefix.resolve();w=o.workspace.resolve();w.mkdir(parents=True,exist_ok=False)
prior=json.load(open(P/'tn10-unified-capture32-runtime/VERIFICATION.json'));m=json.load(open(H/'oracle.json'));rec=m['generations'];base=m['base'];reference=base['source_pin'];target=rec[0]['id']
assert prior['source_manifest_sha256']==m['base_manifest_sha256'] and len(prior['files'])==109
original={f.name:sha(f.read_bytes())for f in src.parent.glob(src.name+'-*')if stat.S_ISREG(f.lstat().st_mode)}
assert original==prior['files'] and src.name=='node'
assert sha(o.source_roster.read_bytes())==m['source_roster']['sha256']
roster=w/'expanded32.roster';shutil.copyfile(o.source_roster,roster)
bodydir=w/'bodies';subprocess.run([sys.executable,str(H/'generate.py'),'--emit',str(bodydir)],check=True,timeout=180)
def clone(name):
    d=w/name;d.mkdir();prefix=d/'node'
    for n in original:shutil.copyfile(src.parent/n,d/n)
    assert tree(prefix)==original;return prefix
def tree(prefix):return {p.name:sha(p.read_bytes())for p in prefix.parent.glob(prefix.name+'-*')if p.is_file()}
def cmdargs(prefix,*args):return [str(binary),'--offline-acquire',str(prefix),str(roster),m['source_roster']['sha256'],*map(str,args)]
def run(prefix,*args,bad=False,expect=None):
    before=tree(prefix);z=subprocess.run(cmdargs(prefix,*args),capture_output=True,text=True,timeout=420)
    if bad:
        assert z.returncode==2,(args,z.returncode,z.stdout,z.stderr);assert tree(prefix)==before,(args,'negative mutated files')
        if expect:assert expect in z.stderr,(expect,z.stderr)
        print('PASS no-write refusal',args[0],z.stderr.strip(),flush=True)
        return z.stderr.strip()
    assert z.returncode==0,(args,z.returncode,z.stdout,z.stderr)
    a=json.loads(z.stdout);return a,before
def state(prefix):
    cat=(prefix.parent/'node-catalog-active.manifest').read_bytes();a=(prefix.parent/'node-sync-active').read_bytes()
    assert a[:8]==b'KBSYACT1' and a[-32:].hex()==sha(a[:40]);return a[8:40].hex(),sha(cat),cat

def status(prefix,expected):
    x,before=run(prefix,'batch-status',reference);assert tree(prefix)==before
    n=x['native'];g=n['progress'];q=x['multiroute']
    assert n['cleanShutdown']and n['genesisVerified']and n['localKnownStatusRows']==1 and not any(n[k]for k in ['synced','currentAdmissionAllowed','currentActiveUtxo','networkStarted'])
    assert g['generationRevision']==expected['revision'] and g['generationDigest']==expected['generation'] and g['catalogDigest']==expected['catalog']
    assert g['checkpointPin']==expected['checkpoint_pin']and g['sourcePin']==reference and g['target']==target and g['targetRow']==31 and g['visibleHeaders']==32
    assert g['isolatedBodies']==expected['isolated_bodies']and g['stagedCount']==0 and g['highWater']==base['high_water']and not g['currentHistoryAuthenticated']and not g['currentAdmissionAllowed']
    assert g['routes']==prior['final']['native']['progress']['routes']and q['awaitingUncaptured']==5 and q['nextRoute']is None
    assert q['closurePin']==(expected['multiroute']['closure_pin']if 'multiroute'in expected else expected['closure_pin']) and q['phasePin']==(expected['multiroute']['phase_pin']if 'multiroute'in expected else expected['phase_pin'])
    assert not any(q[k]for k in ['actualHistoryAuthorized','currentAdmission','activeUtxo','transmissionAllowed'])
    count=expected.get('candidate_count',expected.get('count'));events=expected.get('event_count',20)
    assert q['events']==events
    generation,catalog,cat=state(prefix);assert generation==expected['generation']and catalog==expected['catalog']
    assert cat[:8]==b'KBCAT001' and cat[-32:].hex()==sha(cat[:-32]) and int.from_bytes(cat[201:203],'little')==count
    raw=(prefix.parent/('node-sync-generation-'+generation)).read_bytes();assert sha(raw)==generation and raw[:8]==b'KBSYNC01'and raw[-32:].hex()==sha(raw[:-32])
    assert int.from_bytes(raw[80:82],'little')==count
    t=int.from_bytes(raw[82:86],'little');e=int.from_bytes(raw[86:90],'little');assert 90+t+e+32==len(raw)
    assert sha(raw[90:90+t])==expected.get('tape_sha256',expected.get('tape')) and sha(raw[90+t:-32])==expected['phase_evidence']
    # Exact old immutable ancestry and original evidence objects preserved.
    for name,h in original.items():
        if name.startswith(('node-sync-generation-','node-catalog-candidate-','node-catalog-manifest-')):assert sha((prefix.parent/name).read_bytes())==h,name
    if 'candidate_object'in expected:
        candidate=prefix.parent/('node-catalog-candidate-'+expected['candidate_object']);assert sha(candidate.read_bytes())==expected['candidate_object']
    print('PASS exact native generation',expected['revision'],'evidence',count,'isolated',expected['isolated_bodies'],'refs',expected['input_refs'],flush=True)
    return dict(revision=expected['revision'],generation=g['generationDigest'],catalog=g['catalogDigest'],candidate_count=count,isolated_bodies=g['isolatedBodies'],input_refs=expected['input_refs'],events=events,phase=q['phasePin'],catalog_bytes=len(cat),files=len(before),epoch=n['epoch'])

def bodyargs(r):return ['batch-body',reference,r['id'],str(bodydir/r['body_file']),r['body_sha256']]
# Real source copy, old exact lifecycle accepted by larger bounded runtime.
prefix=clone('migrated');results=[status(prefix,base)];negative=[]
# Wrong digest and malformed root before opening journal/lifecycle.
r=rec[0];negative.append(run(prefix,*bodyargs(r)[:-1],'00'*32,bad=True))
wrong=w/'wrong-root.bin';v=bytearray((bodydir/r['body_file']).read_bytes());v[-1]^=1;wrong.write_bytes(v)
negative.append(run(prefix,'batch-body',reference,r['id'],str(wrong),sha(v),bad=True))
# Genuine SIGKILL of the real production command, observing exact catalog
# ahead of sync pointer. No testing hook or fabricated intent. Repeated
# trials if scheduler misses the narrow interval; each is a fresh copy.
crash=None
for trial in range(1,5):
    if trial!=1:prefix=clone(f'crash-retry{trial}')
    child=subprocess.Popen(cmdargs(prefix,*bodyargs(r)),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    deadline=time.monotonic()+420;observed=False
    try:
        while child.poll()is None and time.monotonic()<deadline:
            g,c,_=state(prefix)
            if g==base['generation']and c==r['catalog']:
                child.kill();observed=True;break
            time.sleep(.001)
        out,err=child.communicate(timeout=30)
    finally:
        if child.poll()is None:child.kill();child.wait(timeout=30)
    g,c,_=state(prefix)
    if not observed or child.returncode!=-signal.SIGKILL or g!=base['generation']or c!=r['catalog']:
        print('Missed exact candidate-ahead timing on attempt',trial,child.returncode,g,c,flush=True);continue
    # Determine exact real lifecycle marker name from original files.
    markers=[prefix.parent/f for f in original if (prefix.parent/f).read_bytes()[:8]==b'KBNODE01'];assert len(markers)==1
    assert markers[0].read_bytes()[9]==0
    intent=(prefix.parent/'node-sync-intent').read_bytes();assert intent[:8]==b'KBSYINT1'and intent[-32:].hex()==sha(intent[:-32])
    assert intent[8:40].hex()==base['generation']and intent[40:72].hex()==r['generation']and intent[72:104].hex()==base['catalog']and intent[104:136].hex()==r['catalog']
    assert sha((prefix.parent/('node-sync-generation-'+r['generation'])).read_bytes())==r['generation']
    crash=dict(trial=trial,signal='SIGKILL',old_active_sync=g,new_active_catalog=c,expected_new_sync=r['generation'],intent_sha256=sha(intent),lifecycle_unclean=True)
    print('PASS genuine native SIGKILL at old64 sync/new65 catalog boundary',crash,flush=True);break
assert crash is not None,'No observed actual candidate-ahead crash boundary'
negative.append(run(prefix,'batch-status',reference,bad=True))
negative.append(run(prefix,'recover',bad=True))
recovered,_=run(prefix,'recover','--prior-process-stopped');assert recovered['cleanShutdown']and recovered['progress']['generationDigest']==r['generation'] and recovered['progress']['catalogDigest']==r['catalog']
results.append(status(prefix,r))
# Duplicate exact body cannot consume an event/catalog generation; body
# wrappers on both native single-route and multi-route path use unique API.
negative.append(run(prefix,*bodyargs(r),bad=True,expect='ProgressExisting'))
negative.append(run(prefix,'body',r['id'],str(bodydir/r['body_file']),r['body_sha256'],bad=True,expect='ProgressExisting'))
for r in rec[1:]:
    x,_=run(prefix,*bodyargs(r));assert x['native']['progress']['generationDigest']==r['generation']
    results.append(status(prefix,r))
# Native size-bounded, exact digest file intake refusal, before state writes.
large=w/'oversized-body.bin';large.write_bytes(b'\0'*(4194304+1));negative.append(run(prefix,'batch-body',reference,target,str(large),sha(large.read_bytes()),bad=True))
# Corrupt active manifest count with fresh checksum, then restore exact
# original bytes. Refused as bounded/corrupt with no further file mutation.
catfile=prefix.parent/'node-catalog-active.manifest';raw=catfile.read_bytes();head=bytearray(raw[:203]);head[201:203]=le(129,2);fake=bytes(head)+bytes(129*113);fake+=bytes.fromhex(sha(fake));catfile.write_bytes(fake)
negative.append(run(prefix,'batch-status',reference,bad=True));catfile.write_bytes(raw)
last=status(prefix,rec[-1]);assert last==results[-1]
assert {f.name:sha(f.read_bytes())for f in src.parent.glob(src.name+'-*')if f.is_file()}==original
assert sha(o.source_roster.read_bytes())==m['source_roster']['sha256']
receipt=dict(scope='Actual native old64-to-new78 candidate evidence, same durable schemas; isolated public source bodies, no current admission or live network.',binary_sha256=sha(binary.read_bytes()),oracle_sha256=sha((H/'oracle.json').read_bytes()),base_verification_sha256=sha((P/'tn10-unified-capture32-runtime/VERIFICATION.json').read_bytes()),old_file_count=len(original),original_unchanged=True,crash=crash,negative=negative,results=results,final=last,files=tree(prefix))
(w/'verification.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
print('PASS actual expanded durable candidate78, 32 isolated original bodies, 321 refs and exact old/new crash recovery; no current admission',flush=True)
