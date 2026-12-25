#!/usr/bin/env python3
"""Actual native watch tokens, archived rooted selection and sealed current
refusal. Only public fixture addresses and archived rows, no signing."""
from pathlib import Path
import json,hashlib,sys,subprocess,runpy
sys.dont_write_bytecode=True
exe,node,seed=map(lambda x:Path(x).resolve(),sys.argv[1:4]);root=Path(sys.argv[4]).resolve()/'wallet-plan-smoke';root.mkdir()
m=json.loads(Path(sys.argv[5]).read_text());P=Path(__file__).resolve().parent.parent
rpc=runpy.run_path(str(P/'rpc-transaction-admission/generate_vectors.py'),run_name='rpc_reference');tn=rpc['tn'];checks=[]
def tree(path):return {str(x.relative_to(path)):hashlib.sha256(x.read_bytes()).hexdigest()for x in sorted(path.rglob('*'))if x.is_file()}
def cmd(x,*args,rc=0):
    r=subprocess.run([str(x),*map(str,args)],input='',text=True,capture_output=True,cwd=root,timeout=300)
    assert r.returncode==rc,(args[0],r.returncode,r.stdout[:512],r.stderr[:1000])
    checks.append((x.name,args[0],rc));return r
def cli(*a,rc=0):
    r=cmd(exe,*a,rc=rc)
    if rc==2:assert not r.stdout.strip() and r.stderr;return None
    assert not r.stderr;return json.loads(r.stdout)
def read_only(d,fn):
    before=tree(d);r=fn();assert tree(d)==before;return r
w=m['watch'];z=m['absent'];dest=m['recipient'];t=m['token']
q=cli('watch-create','devnet',w);assert q['token']==t and q['addresses']==[w] and q['watchOnly'] and not q['ownershipVerified']
a=cli('watch-add',t,z);assert a['token']==m['multiwatch_token'] and a['addresses']==sorted([w,z])
assert cli('watch-show',a['token'])==a and cli('watch-show',t)==q
assert cli('watch-remove',a['token'],z)==q
cli('watch-add',t,w,rc=2);cli('watch-remove',t,z,rc=2)
cli('watch-create','mainnet',w,rc=2)
damaged=t[:-1]+('0' if t[-1]!='0' else '1');cli('watch-show',damaged,rc=2)
cli('sign',t,rc=2);cli('broadcast',t,rc=2)
d=root/'archive';d.mkdir();prefix=d/'private-public-fixture'
for row in (4996,5000):
    cmd(seed,prefix,row)
    for v in [x for x in m['vectors']if x['row']==row]:
        args=['archive-plan',prefix,row,t,dest,w,v['amount'],v['fee'],v['fee'],v['order'],v['max_inputs'],*v['priority']]
        r=read_only(d,lambda:cli(*args))
        assert r['row']==row and r['root']==v['root'] and r['blockId']==v['block']
        for field,expected in [('inputSompi',v['total']),('recipientSompi',v['amount']),('feeSompi',v['fee']),('changeSompi',v['change']),('walletMatureSompi',v['wallet_mature']),('eligibleSompi',v['eligible_total'])]:assert r[field]==str(expected)
        assert r['eligibleCount']==v['eligible_count'] and not r['signaturesVerified'] and not r['ownershipVerified'] and not r['liveAdmissionAllowed']
        for i,x in enumerate(r['selectedInputs']):
            orig=v['chosen'][i]
            assert x==dict(txid=orig['id'],index=orig['index'],amountSompi=str(orig['value']),acceptingDaa=orig['daa'],coinbase=orig['coinbase'])
        for field,k in [('estimatedSignedBytes','estimated_size'),('estimatedComputeMass','compute'),('estimatedTransientMass','transient'),('historicalStorageMass','archive_storage'),('sdkStorageMassDiagnostic','sdk_storage')]:assert r[field]==v['estimate'][k]
        assert r['sdkMinRelayHeuristicSompi']==str(v['estimate']['min_relay_fee'])
        assert r['unsignedTransactionId']==v['id'] and r['unsignedFullHash']==v['full_hash'] and r['canonicalUnsignedHex']==v['unsigned_hex']
        tx=tn['parse'](bytes.fromhex(r['canonicalUnsignedHex']))
        assert all(not i['signatureScript'] for i in tx['inputs'])
        assert rpc['wire'](tx).hex()==r['rpcUnsignedProjectionHex']
        assert read_only(d,lambda:cli(*args))==r # deterministic exact repeated process
    if row==4996:
        read_only(d,lambda:cli('archive-plan',prefix,5000,t,dest,w,1_000_000,1_000_000,1_000_000,'largest',128,rc=2))
read_only(d,lambda:cli('archive-plan',prefix,5000,t,dest,w,1_000_000,1_000_000,1_000_000,'smallest',128,rc=2))
read_only(d,lambda:cli('archive-plan',prefix,5000,t,dest,w,70_000_000_000,1_000_000,1_000_000,'largest',1,rc=2))
read_only(d,lambda:cli('archive-plan',prefix,5000,t,dest,z,1_000_000,1_000_000,1_000_000,'largest',128,rc=2))
read_only(d,lambda:cli('archive-plan',prefix,5000,t,dest,w,1_000_000,1_000_000,999_999,'largest',128,rc=2))
read_only(d,lambda:cli('archive-plan',prefix,5000,t,dest,w,1_000_000,1_000_000,1_000_000,'largest',128,'00'*32+':0',rc=2))
p=Path(str(prefix)+'-active.manifest');original=p.read_bytes();bad=bytearray(original);bad[-1]^=1;p.write_bytes(bad)
read_only(d,lambda:cli('archive-plan',prefix,5000,t,dest,w,1_000_000,1_000_000,1_000_000,'largest',128,rc=2));p.write_bytes(original)
d=root/'tn10';d.mkdir();prefix=d/'node'
watch='kaspatest:qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqhqrxplya'
current=cli('watch-create','testnet-10',watch)['token']
read_only(d,lambda:cli('current-plan',prefix,current,rc=2))
cmd(node,'--offline-node','init',prefix)
r=read_only(d,lambda:cli('current-plan',prefix,current,rc=3))
assert r['draft']is None and not r['liveAdmissionAllowed'] and r['availability']=='UnavailableUnsynced' and r['node']['balance']is None and r['node']['phase']=='GenesisOnly'
cmd(node,'--offline-node','ingest-recorded-evidence',prefix)
r=read_only(d,lambda:cli('current-plan',prefix,current,rc=3))
assert r['draft']is None and r['node']['balance']is None and r['node']['phase']!='GenesisOnly' and r['availability']=='UnavailableUnsynced'
read_only(d,lambda:cli('current-plan',prefix,t,rc=2))
print(json.dumps(dict(native_subprocess_checks=len(checks),planner_checks=[x for x in checks if x[0]==exe.name],
   original_archive_drafts=len(m['vectors']),all_exact_canonical_and_rpc_unsigned=True,all_signatures_empty=True,
   no_read_only_file_mutation=True,current_refused=True,no_signing_or_broadcast=True),indent=2))
