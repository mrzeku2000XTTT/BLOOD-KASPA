"""Offline body-isolation vectors, authentic Go-origin data + deterministic synthetic public cases."""
import argparse,copy,gzip,hashlib,json,runpy,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/'transaction-codec'/'fixtures'))
from blake3_fixture import keyed
# Prior independent full-preimage + ordinary Merkle oracle; don't run its CLI.
prev=runpy.run_path(str(HERE.parent/'cli-replay'/'replay_go_bodies.py'),run_name='body_reference')
full,merkle=prev['tx'],prev['merkle']
def q(n,width=8):return int(n).to_bytes(width,'little')
def var(b):return q(len(b))+b
def blake(data,tag):return hashlib.blake2b(data,key=tag,digest_size=32).digest()
CB=(bytes([1])+bytes(19)).hex()
NATIVE=bytes(20).hex()
MAX=(1<<64)-1

def txid(t):
    v=t['version'];p=q(v,2)+q(len(t['inputs']))
    for i in t['inputs']:
        o=i['previousOutpoint']
        p+=bytes.fromhex(o['transactionId'])+q(o['index'],4)+q(0)+q(i['sequence'])
    p+=q(len(t['outputs']))
    for o in t['outputs']:
        s=bytes.fromhex(o['scriptPublicKey'])
        p+=q(o['value'])+s[:2]+var(s[2:])
        if v==1:p+=b'\0'
    p+=q(t['lockTime'])+bytes.fromhex(t['subnetworkId'])+q(t['gas'])
    payload=bytes.fromhex(t['payload'])
    if v==0:return blake(p+var(payload),b'TransactionID')
    return keyed(keyed(payload,b'PayloadDigest')+keyed(p+q(0),b'TransactionRest'),b'TransactionV1Id')

def mass(t):
    if t['subnetworkId']==CB:return 0,0,t['storageMass']
    size=94+len(bytes.fromhex(t['payload']))+sum(52+(2 if t['version']==1 else 0)+len(bytes.fromhex(i['signatureScript'])) for i in t['inputs'])+sum(18+len(bytes.fromhex(o['scriptPublicKey']))-2 for o in t['outputs'])
    commit=sum((i['computeBudget']*100 if t['version']==1 else i['sigOpCount']*1000) for i in t['inputs'])
    return size+sum(10*len(bytes.fromhex(o['scriptPublicKey'])) for o in t['outputs'])+commit,size*4,t['storageMass']

def sums(txs):return [min(MAX,sum(v)) for v in zip(*(mass(t) for t in txs))] if txs else [0,0,0]
def accepted(txs):
    c,t,s=sums(txs)
    return f'.Accepted(Totals {{compute:{c},transient:{t},storage_commitment:{s}}})'
def root(txs):return merkle([blake(full(t),b'TransactionHash') for t in txs])
def arr(b):return '['+','.join(map(str,b))+']'
def out(v=7):return {'value':v,'scriptPublicKey':'00000102','covenant':None}
def inp(seed=3,index=0,script='0102',budget=0,sigops=1):
    return {'previousOutpoint':{'transactionId':(bytes([seed])*32).hex(),'index':index},'signatureScript':script,'sigOpCount':sigops,'sequence':5,'computeBudget':budget}
def tx(v=0,subnet=NATIVE,gas=0,inputs=None,outputs=None,payload='abcd',storage=0,lock=0):
    return {'version':v,'inputs':[inp()] if inputs is None else inputs,'outputs':[out()] if outputs is None else outputs,
            'lockTime':lock,'subnetworkId':subnet,'gas':gas,'payload':payload,'storageMass':storage}
def lane(n):return (bytes([0,0,0,n])+bytes(16)).hex()
def generate():
    lines=['// Generated from public historical source bodies + deterministic offline fixtures.','namespace kaspa.block_body_validation','']
    records=[]
    def case(name,txs,expected=None,limits=None,expected_root=None,archive=None,preimages=None):
        expected=accepted(txs) if expected is None else expected
        r=root(txs) if expected_root is None else expected_root
        raw=[full(t) for t in txs] if preimages is None else preimages
        lines.extend([f'test "{name}" {{',f'    let txs: Vec<Vec<u8>>=[{",".join(arr(p) for p in raw)}]',
                      '    let limits=default_limits()'])
        for field,value in (limits or {}).items():lines.append(f'    limits.{field}={value}')
        lines.append(f'    assert validate_body(txs,{arr(r)},limits)=={expected}')
        lines.extend(['}',''])
        records.append({'name':name,'transaction_count':len(raw),'root':r.hex(),'expected':expected,'limits':limits or {},
                        'archive':archive})
    # Positive archived data: one non-genesis coinbase-only block from each corpus;
    # plus the first multi-transaction body, verified against source's header hashMerkleRoot.
    for p in sorted((ROOT/'testing/integration/testdata/dags_for_json_tests').glob('*/blocks.json.gz')):
        with gzip.open(p,'rt') as f:
            next(f)
            next(f) # corpus genesis, handled by a distinct path upstream
            for row,line in enumerate(f,1):
                d=json.loads(line)
                if row==1 or len(d['transactions'])>=2:
                    ts=d['transactions'];want=bytes.fromhex(d['header']['hashMerkleRoot'])
                    assert root(ts)==want
                    case(f'archived {p.parent.name} row {row}',ts,archive={'file':str(p.relative_to(ROOT)),
                           'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'row':row,
                           'block_hash':(d.get('verboseData') or {}).get('hash')},expected_root=want)
                if len(d['transactions'])>=2:break
    cb=tx(v=1,subnet=CB,inputs=[],payload='010203')
    a=tx(storage=10)
    b=tx(v=1,subnet=lane(1),gas=7,inputs=[inp(seed=4,budget=2)],storage=20)
    c=copy.deepcopy(b);c['inputs'][0]['previousOutpoint']['transactionId']=(bytes([5])*32).hex();c['gas']=4
    case('coinbase only zero noncontextual mass',[cb])
    case('mixed v0 and v1 valid isolation',[cb,a,b])
    case('no transactions',[],'.Rejected(.NoTransactions)')
    wrong=bytearray(root([cb,a]));wrong[0]^=1
    case('bad merkle before later checks',[cb,a],f'.Rejected(.BadMerkleRoot({arr(wrong)},{arr(root([cb,a]))}))',expected_root=bytes(wrong))
    case('first transaction not coinbase',[a,cb],'.Rejected(.FirstTxNotCoinbase)')
    cb2=copy.deepcopy(cb);cb2['payload']='04'
    case('multiple coinbases tail position zero',[cb,cb2,a],'.Rejected(.MultipleCoinbases(0))')
    case('multiple coinbases tail position one',[cb,a,cb2],'.Rejected(.MultipleCoinbases(1))')
    invalid=tx(inputs=[],lock=9)
    case('transaction isolation before aggregate mass',[cb,a,invalid],f'.Rejected(.TxInIsolationValidationFailed({arr(txid(invalid))},.NoTxInputs))',limits={'compute':0})
    ct,tt,st=sums([cb,a,b])
    case('all three mass limits exactly inclusive',[cb,a,b],limits={'compute':ct,'transient':tt,'storage':st})
    case('compute first even if other dimensions exceed',[cb,a,b],f'.Rejected(.ExceedsComputeMassLimit({ct},{ct-1}))',limits={'compute':ct-1,'transient':tt-1,'storage':st-1})
    case('transient before storage',[cb,a,b],f'.Rejected(.ExceedsTransientMassLimit({tt},{tt-1}))',limits={'transient':tt-1,'storage':st-1})
    case('storage commitment aggregate limit',[cb,a,b],f'.Rejected(.ExceedsStorageMassLimit({st},{st-1}))',limits={'storage':st-1})
    case('lane count native and lane both counted',[cb,a,b],'.Rejected(.ExceedsLanesPerBlockLimit(2,1))',limits={'lanes_per_block':1})
    case('coinbase excluded and gas exactly inclusive',[cb,b,c],limits={'lanes_per_block':1,'gas_per_lane':11})
    case('per lane gas summed independently', [cb,b,c],f'.Rejected(.ExceedsGasPerLaneLimit({arr(bytes.fromhex(lane(1)))},11,10))',limits={'gas_per_lane':10})
    d=copy.deepcopy(c);d['subnetworkId']=lane(2)
    case('different lanes own gas budget',[cb,b,d],limits={'lanes_per_block':2,'gas_per_lane':7})
    many=[tx(v=1,subnet=lane(i),inputs=[inp(seed=i,budget=0)],payload='') for i in range(1,52)]
    case('pinned 50 distinct lanes allowed',[cb]+many[:50])
    case('pinned 51st distinct lane rejected',[cb]+many,'.Rejected(.ExceedsLanesPerBlockLimit(51,50))')
    dup=copy.deepcopy(a);dup['inputs'][0]['signatureScript']='030405'
    assert txid(a)==txid(dup) and full(a)!=full(dup)
    case('duplicate v0 id with distinct full bodies',[cb,a,dup],f'.Rejected(.DuplicateTransactions({arr(txid(a))}))')
    dup1=copy.deepcopy(b);dup1['inputs'][0]['signatureScript']='06070809'
    assert txid(b)==txid(dup1) and full(b)!=full(dup1)
    case('duplicate v1 id with distinct full bodies',[cb,b,dup1],f'.Rejected(.DuplicateTransactions({arr(txid(b))}))')
    other=copy.deepcopy(a);other['payload']='00'
    assert txid(a)!=txid(other)
    op=a['inputs'][0]['previousOutpoint']
    case('duplicate outpoint after distinct ids',[cb,a,other],f'.Rejected(.DoubleSpendInSameBlock({arr(bytes.fromhex(op["transactionId"]))},{op["index"]}))')
    independent=copy.deepcopy(other);independent['inputs'][0]['previousOutpoint']['index']=1
    case('same external id distinct outpoint index',[cb,a,independent])
    chained=tx(inputs=[inp(seed=6)],lock=7)
    chained['inputs'][0]['previousOutpoint']['transactionId']=txid(a).hex()
    case('chained transaction after creator',[cb,a,chained],f'.Rejected(.ChainedTransaction({arr(txid(a))},0))')
    case('chained transaction before creator',[cb,chained,a],f'.Rejected(.ChainedTransaction({arr(txid(a))},0))')
    no_created=copy.deepcopy(chained);no_created['inputs'][0]['previousOutpoint']['index']=1
    case('outpoint index outside body outputs is not a chained outpoint',[cb,a,no_created])
    a_max=copy.deepcopy(a);a_max['storageMass']=MAX
    b_max=copy.deepcopy(b);b_max['storageMass']=MAX
    case('storage sums saturate at u64 MAX',[cb,a_max,b_max],limits={'storage':MAX})
    case('reject truncated transaction bytes',[cb],'.MalformedOrUnsupported',preimages=[full(cb)[:-1]])
    case('reject malformed expected root length',[cb],'.MalformedOrUnsupported',expected_root=b'\0')
    return '\n'.join(lines)+'\n',json.dumps(records,indent=2)+'\n'

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--check',action='store_true');args=p.parse_args()
    src,manifest=generate()
    for target,data in [(HERE/'generated_tests.blood',src),(HERE/'fixture-manifest.json',manifest)]:
        if args.check:
            if target.read_text()!=data:raise SystemExit('fixture drift '+target.name)
        else:target.write_text(data)
    rows=json.loads(manifest)
    print('ok:',len(rows),'independently generated body cases;',sum(x['archive'] is not None for x in rows),'historical bodies')
