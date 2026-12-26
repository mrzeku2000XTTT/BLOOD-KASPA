"""Independent lane replay from original public archive and prior full native
zero-decline accepted-state receipt. No rerun of UTXO state, no network."""
from pathlib import Path
import argparse,hashlib,json,gzip,sys,runpy,subprocess,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent
sys.dont_write_bytecode=True
K=P/'kip21-smt-proof-stream';F=P/'archive-continuous-pruning-full'
old=runpy.run_path(str(K/'generate.py'),run_name='original_smt_math')
sha=old['sha'];hx=bytes.fromhex;le=old['le'];Z=bytes(32);b3=old['b3'];tree=old['tree'];leaf=old['leaf'];proof=old['proof'];seq=old['seq'];branch=old['branch'];canon=old['canon'];blockhash=old['blockhash']
archive=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--emit',type=Path);p.add_argument('--protoc',default=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'));o=p.parse_args()
proto=o.protoc;assert proto
full=json.loads((F/'source-receipt.json').read_text());first=json.loads((K/'FIXTURES.json').read_text())
assert sha(archive.read_bytes())==first['archive_sha256']==full['original_source_sha256']
assert full['source_rows']==5000 and full['stats']['declined_source_evaluations']==0
with gzip.open(archive,'rt') as f:cfg=json.loads(next(f));B=[json.loads(next(f))for _ in range(5001)]
assert cfg['skip_proof_of_work'] and cfg['blockrate']['finality_depth']==200
heads=[b['header']for b in B];ids=[hx(h['hash'])for h in heads];idx={x.hex():i for i,x in enumerate(ids)};assert len(idx)==5001
raw=[canon(h)for h in heads];assert all(hashlib.blake2b(r,key=b'BlockHash',digest_size=32).digest()==i for r,i in zip(raw,ids))
# Reconstruct exact prior complete native source pin independently from original
# canonical preimages, and derive every selected parent from all direct parents.
source_pin=sha(b'KBPFAU01'+le(len(ids))+b''.join(h+le(len(r))+r for h,r in zip(ids,raw)))
assert source_pin==full['source_pin']
SP=[0]
for i,h in enumerate(heads[1:],1):
    q=[idx[x]for x in h['parentsByLevel'][0]];assert q and max(q)<i
    s=max(q,key=lambda j:(int(heads[j]['blueWork'],16),ids[j]));assert s==q[0]
    assert heads[s]['blueScore']<h['blueScore'];SP.append(s)
# Prior actual first320 independent lane receipt. New suffix derives per-merge
# activity from original transactions; all ordinary rows accepted per verified
# prior full original native body-state replay (explicitly zero declined).
tx=runpy.run_path(str(P/'block-body-validation/generate.py'),run_name='original_public_transactions')
from functools import lru_cache
@lru_cache(None)
def miner(j):
    h=heads[j];t=B[j]['transactions'][0];w=hx(h['blueWork']).lstrip(b'\0')
    return b3('SeqCommitMinerPayloadLeaf',ids[j]+le(len(w))+w+b3('PayloadDigest',hx(t['payload'])))
@lru_cache(None)
def tx_meta(j,k):
    t=B[j]['transactions'][k];return tx['txid'](t),t['version'],hx(t['subnetworkId'])
def merkle(v):
    if not v:return Z
    while len(v)>1:v=[branch(v[i],v[i+1]if i+1<len(v)else Z)for i in range(0,len(v),2)]
    return v[0]
# 5001 original canonical headers independent; first320 exact earlier native
# original state receipt, then actual accepted source roster for 4680 children.
live={0:{}};roots=[];payloads={};shortcuts=[0];changed=[]
prior={x['row']:x for x in first['actual']};frames={x['row']:x for x in full['frames']}
for i in range(1,5001):
    h=heads[i];s=SP[i];bs=h['blueScore'];ph=heads[s]
    j=s
    while j and heads[j]['blueScore']>=bs-200:j=SP[j]
    shortcuts.append(j);parent=hx(ph['acceptedIdMerkleRoot']);shortcut=hx(heads[j]['acceptedIdMerkleRoot'])
    if i<=320:
        oldr=prior[i];assert oldr['point']==ids[i].hex() and oldr['parent']==s and oldr['shortcut']==j and oldr['sequence']==h['acceptedIdMerkleRoot']
        st={hx(x['key']):(hx(x['tip']),x['score'])for x in oldr['lanes']};payload=hx(oldr['payload'])
    else:
        r=frames[i];assert r['id']==ids[i].hex() and r['sequence']==h['acceptedIdMerkleRoot'] and r['selected']==s and not r['declined']
        m=r['merges'];assert m[0]==s and len(set(m))==len(m) and max(m)<i
        st={k:v for k,v in live[s].items() if bs-v[1]<=200}
        context=b3('SeqCommitMergesetContext',le(ph['timestamp'])+le(h['daaScore'])+le(bs))
        groups={};n=0
        for j0 in m:
            for k in range(0 if j0==s else 1,len(B[j0]['transactions'])):
                tid,version,lane=tx_meta(j0,k)
                lk=b3('SeqCommitLaneKey',lane)
                groups.setdefault(lk,[]).append(b3('SeqCommitActivityLeaf',tid+le(version,2)+le(n,4)));n+=1
        assert n==r['accepted']+1,(i,n,r['accepted'])
        for k,a in groups.items():
            ref=st.get(k,(parent,0))[0]
            st[k]=b3('SeqCommitLaneTip',ref+k+merkle(a)+context),bs
        payload=branch(context,merkle([miner(x)for x in m]))
    rt=tree([(k,leaf(t,b))for k,(t,b)in sorted(st.items())]);want=hx(h['acceptedIdMerkleRoot'])
    assert seq(rt,payload,parent,shortcut)==want,(i,'sequence mismatch')
    if i<=320:assert rt.hex()==oldr['root']
    live[i]=st;roots.append(rt);payloads[i]=payload
    if i%1000==0:print('original canonical sequence checked',i,flush=True)
assert len(roots)==5000
# Native receiver independently checks projected canonical parent graph
# (each header's actual parent hashes and highest weight), not a caller
# selected chain list. Full proof source digest above is checked again separately
# from its compact per-point fixture. Pin compact per-point evidence includes
# actual canonical point, relay and every direct-parent candidate of each link.
def var(x):
    z=bytearray()
    while x>=128:z.append((x&127)|128);x>>=7
    return bytes(z+bytes([x]))
def env(f,b):return var(f*8+2)+var(len(b))+b
def group(rs):return le(len(rs))+b''.join(le(len(x))+x for x in rs)
def request(point):return env(59,bytes([10,34,10,32])+point)
ACK=env(63,b'')
def transcript(points):
    return sha(b'KBMSMW01'+b''.join(bytes([d])+le(len(w))+hx(sha(w))for d,w in points))
def events(p,meta,chunks):
    out=[(0,request(p)),(1,meta)]
    for i,c in enumerate(chunks,1):
        out.append((1,c))
        if i%10==0 and i<len(chunks):out.append((0,ACK))
    return out
def casewire(row,relay,point,parent,shortcut,genesis,pointwire,parentwire,shortcutwire,st,rt,payload,parent_seq,seq_hash,context,synthetic=False,chunk=4096):
    lanes=[(k,t,b)for k,(t,b)in sorted(st.items())];items=[(k,leaf(t,b))for k,t,b in lanes]
    assert tree(items)==rt
    md=env(60,old['mdwire'](rt,payload,parent_seq,len(lanes),proto))
    rows=[(k,t,b,proof(items,k)if n%1048576==0 else b'')for n,(k,t,b)in enumerate(lanes)]
    ch=[env(61,old['lanewire'](rows[i:i+chunk],proto))for i in range(0,len(rows),chunk)]
    assert len(ch)>0
    ev=events(point,md,ch)
    # Context file contains no response bytes. Header-only provenance.
    data=b'KBMSMC01'+le(row)+le(relay)+le(200)+point+parent+shortcut+genesis+rt+seq_hash+le(len(lanes))+le(len(ch))+hx(transcript(ev))+group([pointwire,parentwire,shortcutwire])+context
    prod=b'KBMSMP01'+group([md,*ch])
    # independently encode tamper unsampled second leaf; first valid proof
    # still verifies, whole root rejects. For 1 lane sample fails instead.
    bad=list(rows);k,t,b,pr=bad[-1];bad[-1]=k,bytes([t[0]^1])+t[1:],b,pr
    badch=[env(61,old['lanewire'](bad[i:i+chunk],proto))for i in range(0,len(rows),chunk)]
    neg=b'KBMSMP01'+group([md,*badch])
    if len(rows)>=2:
        dup=list(rows);k,t,b,pr=dup[-1];dup[-1]=rows[0][0],t,b,pr
        reorder=list(rows)
        k,t,b,pr=reorder[0];k2,t2,b2,pr2=reorder[1];reorder[0]=(k2,t2,b2,proof(items,k2));reorder[1]=(k,t,b,b'')
        negdup=b'KBMSMP01'+group([md,*[env(61,old['lanewire'](dup[i:i+chunk],proto))for i in range(0,len(rows),chunk)]])
        negord=b'KBMSMP01'+group([md,*[env(61,old['lanewire'](reorder[i:i+chunk],proto))for i in range(0,len(rows),chunk)]])
    else:negdup=negord=b''
    d=dict(row=row,relay=relay,point=point.hex(),parent=parent.hex(),shortcut=shortcut.hex(),sequence=seq_hash.hex(),root=rt.hex(),lanes=len(rows),chunks=len(ch),acks=(len(ch)-1)//10,transcript=transcript(ev),context_pin=sha(data),producer_pin=sha(prod),tamper_pin=sha(neg),duplicate_pin=sha(negdup),reorder_pin=sha(negord),synthetic=synthetic,context_bytes=len(data),producer_bytes=len(prod))
    return d,data,prod,neg,negdup,negord,ev
# Actual point and relay headers and full transitive selected shortcut path,
# direct parent candidates for each link (unique sorted rows). Full native
# source provenance pin baked into header projection; native checks raw
# canonical header hash and topology of all selected links.
cases=[]
for c in full['changes']:
    i,relay=c['point'],c['row'];assert heads[relay]['pruningPoint']==ids[i].hex() and c['point_sequence']==heads[i]['acceptedIdMerkleRoot'] and c['point_id']==ids[i].hex()
    j=i;chain=[i]
    while j!=shortcuts[i]:j=SP[j];chain.append(j)
    assert 1<len(chain)<=201
    need=set(chain+[0,relay])
    for j in chain[:-1]:need.update(idx[x]for x in heads[j]['parentsByLevel'][0])
    # complete declared parent candidates are supplied as canonical raw
    # preimages with original row number. Native never trusts a selected hint.
    ctx=hx(source_pin)+le(len(chain))+le(len(need))+b''.join(le(j)+ids[j]+le(len(raw[j]))+raw[j]for j in sorted(need))
    e=casewire(i,relay,ids[i],ids[SP[i]],ids[shortcuts[i]],ids[0],*[old['headwire'](heads[j],proto)for j in (i,SP[i],shortcuts[i])],live[i],roots[i-1],payloads[i],hx(heads[SP[i]]['acceptedIdMerkleRoot']),hx(heads[i]['acceptedIdMerkleRoot']),ctx)
    e[0].update(shortcut_row=shortcuts[i],parent_row=SP[i],chain_links=len(chain)-1,context_rows=len(need),point_score=heads[i]['blueScore'],relay_id=ids[relay].hex(),utxo_root=heads[i]['utxoCommitment'])
    cases.append(e)
print('actual all22 pruning points reconstructed',[(x[0]['row'],x[0]['lanes'])for x in cases],flush=True)
# Separate synthetic 11 single-lane chunks: real count/ack handling but no
# authentic current/archival header. Another 4097 case exact real chunk bound
# tested in native pure root/stream; no original archive has such lane counts.
for n,chunk in ((11,1),(4097,4096)):
    st={int(i).to_bytes(32,'big'):(b3('SeqCommitActiveLeaf',le(i)),1+i%5)for i in range(n)}
    rt=tree([(k,leaf(t,b))for k,(t,b)in sorted(st.items())]);payload=b3('SeqCommitMergesetContext',b'synthetic scalability')
    ps=hx(heads[0]['acceptedIdMerkleRoot']);sq=seq(rt,payload,ps,ps)
    h=dict(heads[1]);h.update(blueScore=5,daaScore=4,acceptedIdMerkleRoot=sq.hex(),nonce=n);h['hash']=blockhash(h)
    e=casewire(100000+n,0,hx(h['hash']),ids[0],ids[0],ids[0],old['headwire'](h,proto),old['headwire'](heads[0],proto),old['headwire'](heads[0],proto),st,rt,payload,ps,sq,b'',True,chunk)
    cases.append(e)
# Pin all exact headers / receipt plus actual derived point roots, no private inputs.
d=dict(scope='22 exact original Custom450 skip-PoW pruning points with independently reconstructed KIP21 lanes/sequence; distinct synthetic flow tests, no live adoption',
    original_archive_sha256=sha(archive.read_bytes()),full_native_replay_receipt_sha256=sha((F/'source-receipt.json').read_bytes()),full_native_verification_sha256=sha((F/'verification.log').read_bytes()),first320_receipt_sha256=sha((K/'FIXTURES.json').read_bytes()),source_pin=source_pin,original_rows=5001,sequence_transitions=5000,all_sequence_commitments_match=True,actual_points=22,actual_roots_unique=len({x[0]['root']for x in cases if not x[0]['synthetic']}),actual_max_lanes=max(x[0]['lanes']for x in cases if not x[0]['synthetic']),sequence_digest=sha(b''.join(roots)),cases=[x[0]for x in cases])
assert d['actual_roots_unique']==22
def write(name,text):
    p=H/name
    if o.write:p.write_text(text)
    else:assert p.read_text()==text,name
write('FIXTURES.json',json.dumps(d,indent=2)+'\n')
def arr(x):return '['+','.join(map(str,hx(x)))+']'
pins=['namespace kaspa.archive_smt_multi','priv fn source_pin()->Vec<u8>{'+arr(source_pin)+'}']
pins+=['priv fn expected_pin(row:u64)->Option<Vec<u8>>{']
for x,*_ in cases:pins.append(f' if row=={x["row"]}{{return .Some({arr(x["context_pin"])})}}')
pins+=[' .None','}']
for field in ('producer_pin','tamper_pin','duplicate_pin','reorder_pin'):
    pins+=['priv fn expected_'+field+'(row:u64)->Option<Vec<u8>>{']
    for x,*_ in cases:pins.append(f' if row=={x["row"]}{{return .Some({arr(x[field])})}}')
    pins+=[' .None','}']
write('core/pins.blood','\n'.join(pins)+'\n')
if o.emit:
    o.emit.mkdir(exist_ok=True)
    for x,ctx,prod,tamp,dup,order,ev in cases:
        i=x['row']
        for k,b in [('context',ctx),('producer',prod),('tamper',tamp),('duplicate',dup),('reorder',order)]:
            if b:(o.emit/f'{i}-{k}.bin').write_bytes(b)
        # Actual capture independent expected raw events available only at harness;
        # client inputs never contain producer responses.
        if x['lanes']<=11:
            (o.emit/f'{i}-events.json').write_text(json.dumps([dict(direction='recv'if v else 'send',wire_hex=w.hex(),wire_sha256=sha(w),wire_bytes=len(w))for v,w in ev]))
print('checked',len(cases),'fixture pins and distinct',d['actual_roots_unique'],'real original roots',flush=True)
