#!/usr/bin/env python3
"""Actual separate release CLI processes against genuine public archival
fixture disk state. File contents and all disk bytes rechecked; no signing."""
from pathlib import Path
import sys,hashlib,json,subprocess,copy
sys.dont_write_bytecode=True
exe,provision=map(lambda x:Path(x).resolve(),sys.argv[1:3]);root=Path(sys.argv[3]).resolve()/'wallet-file-smoke';root.mkdir()
m=json.loads(Path(sys.argv[4]).read_text());checks=[]
archive=root/'archive';archive.mkdir();files=root/'files';files.mkdir();prefix=archive/'archive-fixture'
def tree(p):return {str(x.relative_to(p)):('symlink:'+str(x.readlink())if x.is_symlink()else hashlib.sha256(x.read_bytes()).hexdigest())for x in sorted(p.rglob('*'))if x.is_file()or x.is_symlink()}
def cmd(exe,*a,rc=0):
    r=subprocess.run([str(exe),*map(str,a)],input='',text=True,capture_output=True,cwd=root,timeout=300)
    assert r.returncode==rc,(a[0],r.returncode,r.stdout[:256],r.stderr[:512]);checks.append((exe.name,str(a[0]) if isinstance(a[0],str) else "provision-public-archive",rc))
    if rc==0:assert not r.stderr
    else:assert not r.stdout.strip() and r.stderr
    return r.stdout

def ro(*a,rc=0):
    before=tree(root);s=cmd(exe,*a,rc=rc);assert tree(root)==before;return s

def encode(v):return 'PSKB'+json.dumps(v,separators=(',',':')).encode().hex()
def arguments(v,fn,f,**kw):
    return [fn,prefix,kw.get('row',v['row']),kw.get('watch',m['token']),kw.get('recipient',m['recipient']),kw.get('change',m['watch']),kw.get('amount',v['amount']),kw.get('fee',v['fee']),kw.get('cap',v['fee']),f]
for row in (4996,5000):
    cmd(provision,prefix,row)
    for v in [x for x in m['vectors']if x['row']==row]:
        raw=files/f"case-{v['case']}.hex";raw.write_text(v['unsigned_hex']+'\n')
        output=ro(*arguments(v,'export-archive',raw));assert output==v['packet']+'\n'
        p=files/f"case-{v['case']}.pskb";p.write_text(output)
        a=json.loads(ro('inspect',p));assert a==dict(claimedTransactionId=v['id'],inputs=2,outputs=2,rootedFixtureInputs=False,preimages=None,liveAdmissionAllowed=False)
        r=json.loads(ro(*arguments(v,'review-archive',p)))
        assert r['scope']=='public-archive-fixture-only' and r['row']==row and r['root']==v['root'] and r['blockId']==v['block']
        assert r['transactionId']==v['id'] and r['unsignedFullHash']==v['full_hash'] and r['canonicalUnsignedHex']==v['unsigned_hex']
        assert r['rootedFixtureInputs'] and r['exactReviewPolicyMatched'] and not any(r[k]for k in ['signaturesVerified','ownershipVerified','currentSpendability','liveAdmissionAllowed'])
        assert r['inputSompi']==str(v['input_total']) and r['feeSompi']==str(v['fee'])
        assert r['outputs'][0]==dict(address=m['recipient'],amountSompi=str(v['amount']),scriptPublicKey=r['outputs'][0]['scriptPublicKey'])
        assert r['outputs'][1]['address']==m['watch'] and r['outputs'][1]['amountSompi']==str(v['change'])
        for got,want in zip(r['preimages'],v['preimages']):assert got==dict(input=want['index'],sighashType=1,preimageHex=want['preimageHex'],digestHex=want['digestHex'])
        assert len(r['preimages'])==len(v['preimages'])==2
        # Reopening exact canonical packet and file review is deterministic.
        assert json.loads(ro(*arguments(v,'review-archive',p)))==r
    if row==4996:
        ro(*arguments(v,'review-archive',p,row=5000),rc=2)
# Current archive is 5000 now; use its genuine last priority-first draft.
v=m['vectors'][-1];p=files/f"case-{v['case']}.pskb";a=json.loads(bytes.fromhex(v['packet'][4:]));bad=files/'mutation.pskb'
for name,edit,parse_expected in [
    ('modified amount',lambda o:o[0]['inputs'][0]['utxoEntry'].__setitem__('amount',1),True),
    ('modified DAA',lambda o:o[0]['inputs'][0]['utxoEntry'].__setitem__('blockDaaScore',1),True),
    ('modified id',lambda o:o[0]['global'].__setitem__('id','00'*32),True),
    ('modified recipient amount',lambda o:o[0]['outputs'][0].__setitem__('amount',1),True),
    ('modified mode',lambda o:o[0]['inputs'][0].__setitem__('sighashType',129),False),
    ('nonempty signature',lambda o:o[0]['inputs'][0].__setitem__('finalScriptSig','00'),False),
    ('extra metadata',lambda o:o[0]['global'].__setitem__('unknown',True),False),
    ('unbound outpoint',lambda o:o[0]['inputs'][0]['previousOutpoint'].__setitem__('transactionId','00'*32),True),
]:
    b=copy.deepcopy(a);edit(b);bad.write_text(encode(b));ro('inspect',bad,rc=0 if parse_expected else 2);ro(*arguments(v,'review-archive',bad),rc=2)
# Refuse noncanonical JSON, roots and explicit policy mutations.
for s in [v['packet']+'\n\n','PSKB00','PSKB'+json.dumps(a).encode().hex(),'PSKB'+'ff'*140000]:
    bad.write_text(s);ro('inspect',bad,rc=2)
for kw in [dict(amount=v['amount']+1),dict(cap=v['fee']-1),dict(fee=v['fee']+1,cap=v['fee']+1),dict(change=m['absent']),dict(recipient=m['absent'])]:
    ro(*arguments(v,'review-archive',p,**kw),rc=2)
link=files/'symlink.pskb';link.symlink_to(p.name);ro('inspect',link,rc=2)
ro('inspect',files/'missing.pskb',rc=2)
ro('current-review',rc=2);ro('sign',p,rc=2);ro('broadcast',p,rc=2)
print(json.dumps(dict(native_subprocess_checks=len(checks),file_cli_checks=sum(c[0]==exe.name for c in checks),public_archive_drafts=len(m['vectors']),
   exact_pskb_packets=3,exact_input_preimage_checks=6,fixture_only=True,no_ownership_or_current_authority=True,all_read_only_file_bytes_unchanged=True,all_invalid_controls_refused=True,
   commands=checks),indent=2))
