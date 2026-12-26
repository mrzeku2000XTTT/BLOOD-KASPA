#!/usr/bin/env python3
"""Independent original Custom450 public archive IBD range/locator/body oracle.
Real original headers/transactions, reconstructed exact protobuf wire, not a
historical captured peer transcript or current accepted state. Producer body
source is split from client expected header/metadata sources.
"""
from pathlib import Path
import argparse,ast,gzip,hashlib,importlib.util,json,shutil,subprocess,sys
D=Path(__file__).resolve().parent;P=D.parent;U=P.parent;SCHEMA=U/'protocol/p2p/proto'
sys.dont_write_bytecode=True;sys.path.insert(0,str(P/'transaction-codec/fixtures'));from blake3_fixture import keyed
spec=importlib.util.spec_from_file_location('archive_smt_oracle',P/'kip21-smt-proof-stream/generate.py');smt=importlib.util.module_from_spec(spec);spec.loader.exec_module(smt)
sha=lambda b:hashlib.sha256(b).digest();q=smt.quote;h=bytes.fromhex;z=bytes(32);le=lambda n,w=8:int(n).to_bytes(w,'little')
LOW=206;HIGH=320;HIST_SINK=1199;ROUTE=77;CHUNK=24;ACOUNT=1200
AP=U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
PIN='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
ARCHIVE_SHA='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'

def defs(file,names,scope):
    f=ast.parse(file.read_text());items=[x for x in f.body if isinstance(x,ast.FunctionDef) and x.name in names];assert {x.name for x in items}==set(names)
    exec(compile(ast.Module(body=items,type_ignores=[]),str(file),'exec'),scope);return scope

def vi(n):
    o=bytearray()
    while n>=128:o.append(n&127|128);n>>=7
    o.append(n);return bytes(o)
def fld(n,v):return vi(n*8+2)+vi(len(v))+v
def scalar(n,v):return vi(n*8)+vi(v) if v else b''
def env(f,b=b'',req=0,res=0):return fld(f,b)+scalar(101,res)+scalar(102,req)
def hf(n,v):return fld(n,fld(1,v))
def encode_tx(t):
    v=t['version']; text=' '.join([f'version:{v}',f'lockTime:{t["lockTime"]}',f'subnetworkId {{bytes:{q(h(t["subnetworkId"]))}}}',f'gas:{t["gas"]}',f'payload:{q(h(t["payload"]))}',f'storage_mass:{t["storageMass"]}'])
    assert v in (0,1)
    for s in t['inputs']:
        op=s['previousOutpoint'];cc=s['sigOpCount'] if v==0 else s['computeBudget'];text+=f' inputs {{previousOutpoint {{transactionId {{bytes:{q(h(op["transactionId"]))}}} index:{op["index"]}}} signatureScript:{q(h(s["signatureScript"]))} sequence:{s["sequence"]} compute_commit:{cc}}}'
    for x in t['outputs']:
        assert x['covenant'] is None;sp=h(x['scriptPublicKey']);text+=f' outputs {{value:{x["value"]} scriptPublicKey {{script:{q(sp[2:])} version:{int.from_bytes(sp[:2],"little")}}}}}'
    return text

def main():
    a=argparse.ArgumentParser();a.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'));a.add_argument('--write',action='store_true');a.add_argument('--emit',type=Path);o=a.parse_args();pro=str(Path(o.protoc).resolve(strict=True))
    assert sha(AP.read_bytes()).hex()==ARCHIVE_SHA
    with gzip.open(AP,'rt') as f:cfg=json.loads(next(f));rows=[json.loads(next(f)) for _ in range(ACOUNT)]
    hs=[x['header'] for x in rows];assert cfg['skip_proof_of_work'] and cfg['blockrate']['pruning_depth']==450 and cfg['blockrate']['finality_depth']==200
    pre=[smt.canon(x) for x in hs];ids=[h(x['hash']) for x in hs];assert all(hashlib.blake2b(v,key=b'BlockHash',digest_size=32).digest()==i for v,i in zip(pre,ids));index={x:i for i,x in enumerate(ids)};assert len(index)==ACOUNT
    # The opaque native archive authority independently validates this exact
    # pinned canonical source and original all-blue pruning history.
    source=b'KBAIBH01'+le(ACOUNT)+b''.join(i+le(len(v))+v for i,v in zip(ids,pre));authority_pin=sha(b'KBPFAU01'+source[8:]);assert authority_pin.hex()==PIN
    past=[];sp=[];merges=[]
    for i,x in enumerate(hs):
        parents=[index[h(y)] for y in x['parentsByLevel'][0]] if x['parentsByLevel'] else [];p={i}
        for k in parents:p|=past[k]
        past.append(p);sp.append(parents[0] if parents else None)
        ms=sorted(p-{i}-past[parents[0]],key=lambda k:(int(hs[k]['blueWork'],16),ids[k])) if parents else []
        merges.append([parents[0]]+ms if parents else [])
    chain=[HIGH];cur=HIGH
    while cur!=LOW:cur=sp[cur];assert cur is not None;chain.append(cur)
    chain.reverse();assert len(chain)==42
    # Actual Rust antipast_hashes_between for this selected-chain path, with
    # all-blue retained archive: filter original low's DAG past and append high.
    order=[]
    for cur in chain[1:]:order.extend(x for x in merges[cur] if x not in past[LOW])
    order.append(HIGH);assert len(order)==115 and len(set(order))==115 and set(order)==past[HIGH]-past[LOW]
    txpre=defs(P/'cli-replay/replay_go_bodies.py',{'tx'},{'q':le,'h':h,'var':lambda x:le(len(x))+x})['tx']
    txid=defs(P/'block-body-validation/generate.py',{'txid'},{'q':le,'var':lambda x:le(len(x))+x,'blake':lambda x,k:hashlib.blake2b(x,key=k,digest_size=32).digest(),'keyed':keyed})['txid']
    def merkle(fs):
        while len(fs)>1:fs=[hashlib.blake2b(fs[i]+(fs[i+1] if i+1<len(fs) else z),key=b'MerkleBranchHash',digest_size=32).digest() for i in range(0,len(fs),2)]
        return fs[0]
    meta=b'KBAIBM01'+le(len(order));bodyfile=b'KBAIBB01'+le(len(order));raws=[];headers=[];mrows=[]
    for i in order:
        txs=rows[i]['transactions'];txids=[txid(t) for t in txs];fulls=[hashlib.blake2b(txpre(t),key=b'TransactionHash',digest_size=32).digest() for t in txs]
        assert merkle(fulls)==h(hs[i]['hashMerkleRoot'])
        body=smt.pack('BlockBodyMessage',' '.join('transactions {'+encode_tx(t)+'}' for t in txs),pro)
        hw=smt.headwire(hs[i],pro);headers.append(hw);raws.append(body);assert len(body)>0 and len(body)<65536 and len(hw)<65536
        meta+=le(i)+ids[i]+le(len(hw))+hw+le(len(body))+sha(body)+le(len(txs))+b''.join(t+f for t,f in zip(txids,fulls))
        bodyfile+=le(i)+le(len(body))+body
        mrows.append(dict(row=i,id=ids[i].hex(),header_wire_sha=sha(hw).hex(),header_canonical_sha=sha(pre[i]).hex(),body_sha=sha(body).hex(),body_bytes=len(body),body_merkle=merkle(fulls).hex(),transactions=len(txs),txids=[x.hex() for x in txids],full_hashes=[x.hex() for x in fulls]))
    plan_pin=sha(b'KBAIBD01'+authority_pin+sha(meta)+le(LOW)+le(HIGH)+le(len(order))+b''.join(le(x) for x in order))
    events=[];requests=[]
    def put(direction,field,raw,req=0,res=0):
        events.append(dict(direction=direction,field=field,request_id=req,response_id=res,wire_sha256=sha(raw).hex(),wire_bytes=len(raw)))
        if direction=='send':requests.append(raw)
    def locator(lo,hi):
        n=hi;step=1;out=[]
        while n>lo:
            out.append(chain[n]);
            if n<step:break
            n-=step;step*=2
        out.append(chain[lo]);return out
    zooms=[];hi=len(chain)-1;lp=locator(0,hi);put('send',53,env(53));put('recv',54,env(54,b''.join(hf(1,ids[i]) for i in lp)));zooms.append(lp)
    while len(lp)>2:
        hi=chain.index(lp[-2]);payload=hf(1,ids[LOW])+hf(2,ids[chain[hi]]);put('send',53,env(53,payload));lp=locator(0,hi);put('recv',54,env(54,b''.join(hf(1,ids[i]) for i in lp)));zooms.append(lp)
    put('send',45,env(45,hf(1,ids[LOW])+hf(2,ids[HIGH])))
    for r in range(0,len(headers),CHUNK):
        payload=b''.join(fld(1,x) for x in headers[r:r+CHUNK]);assert len(payload)<65536
        put('recv',41,env(41,payload));put('send',42,env(42))
    put('recv',43,env(43))
    for r in range(0,len(raws),99):
        raw=env(58,b''.join(hf(1,ids[x]) for x in order[r:r+99]),req=ROUTE);put('send',58,raw,ROUTE)
        for body in raws[r:r+99]:put('recv',57,env(57,body,res=ROUTE),res=ROUTE)
    assert len(events)==139, len(events)
    receipt=dict(scope='Original public Custom450 skip-PoW archival IBD witness only; exact independent source/selected chain/antipast/transaction hash and reconstructed protobuf bytes; not historical traffic/current proof',archive_sha256=ARCHIVE_SHA,authority_pin=PIN,source_sha256=sha(source).hex(),metadata_sha256=sha(meta).hex(),producer_body_sha256=sha(bodyfile).hex(),plan_pin=plan_pin.hex(),point_row=LOW,point=ids[LOW].hex(),historical_sink_row=HIST_SINK,high_row=HIGH,high=ids[HIGH].hex(),history=[0,206],chain=chain,header_body_order=order,locator_responses=zooms,header_chunks=[24,24,24,24,19],body_batches=[99,16],body_route=ROUTE,app_frames=events,rows=mrows,protoc=subprocess.check_output([pro,'--version'],text=True).strip())
    pin_text='namespace kaspa.archive_ibd_wire\n'+''.join(f'priv fn {k}()->Vec<u8>{{{list(v)}}}\n' for k,v in [('source_sha',sha(source)),('metadata_sha',sha(meta)),('authority_sha',authority_pin),('plan_sha',plan_pin)])
    text=json.dumps(receipt,indent=2)+'\n';
    for f,data in [(D/'common/pins.blood',pin_text),(D/'FIXTURES.json',text)]:
        if o.write:f.write_text(data)
        else:assert f.read_text()==data,f.name
    if o.emit:
        o.emit.mkdir(parents=True,exist_ok=True);(o.emit/'headers.bin').write_bytes(source);(o.emit/'metadata.bin').write_bytes(meta);(o.emit/'producer-bodies.bin').write_bytes(bodyfile)
    print('Original archival source: 1200 exact canonical header ids; actual selected chain42 incl p206; 115 identified range headers/bodies; 5 locator responses, five 24/24/24/24/19 chunks, 99+16 bodies; 139 application frames; no current authority',flush=True)
if __name__=='__main__':main()
