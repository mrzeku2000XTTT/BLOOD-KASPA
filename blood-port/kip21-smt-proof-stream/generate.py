#!/usr/bin/env python3
"""Independent top-down 256-bit SLO SMT oracle, exact original public Custom450
archive sequence commitments, and separately synthetic protocol/proof vectors.
No current authority. Original archive's skip-PoW test configuration is explicit.
"""
from pathlib import Path
import argparse, gzip, hashlib, json, re, subprocess, shutil, sys
D=Path(__file__).resolve().parent; P=D.parent; U=P.parent; SCHEMA=U/'protocol/p2p/proto'
sys.dont_write_bytecode=True;sys.path.insert(0,str(P/'transaction-codec/fixtures'));from blake3_fixture import keyed
sha=lambda x:hashlib.sha256(x).hexdigest();Z=bytes(32);hx=bytes.fromhex
le=lambda n,w=8:int(n).to_bytes(w,'little')
b3=lambda tag,data:keyed(data,tag.encode())
node=lambda a,b:b3('SeqCommitActiveNode',a+b)
coll=lambda a,b:b3('SeqCommitActiveCollapsedNode',a+b)
leaf=lambda tip,score:b3('SeqCommitActiveLeaf',tip+le(score))
branch=lambda a,b:b3('SeqCommitmentMerkleBranchHash',a+b)
seq=lambda root,payload,parent,shortcut:branch(parent,branch(b3('SeqCommitActivityRoot',shortcut+root),payload))
E=[Z]
for _ in range(256):E.append(node(E[-1],E[-1]))
def bit(k,d):return bool(k[d//8]&(0x80>>(d%8)))
def tree(items,d=0):
    if not items:return E[256-d]
    if len(items)==1:return coll(*items[0])
    assert d<256
    return node(tree([x for x in items if not bit(x[0],d)],d+1),tree([x for x in items if bit(x[0],d)],d+1))
def proof(items,k):
    a=items[:];bitmap=bytearray(32);siblings=[];depth=0
    while depth<256 and len(a)>1:
        side=bit(k,depth);sib=tree([x for x in a if bit(x[0],depth)!=side],depth+1)
        if sib==E[255-depth]:bitmap[depth//8]|=1<<(depth%8)
        else:siblings.append(sib)
        a=[x for x in a if bit(x[0],depth)==side];depth+=1
    assert len(a)==1 and a[0][0]==k
    terminal=bytes([0]) if depth==256 else bytes([1,depth])
    return bytes(bitmap)+terminal+b''.join(siblings)
def keypair(i):
    k=bytes([i>>8,i&255])+bytes((j*31+i*7)%256 for j in range(2,32))
    v=bytes((j*13+i*17+1)%256 for j in range(32));return k,v
def highstack(i):
    k=bytes(255 if i>=8*(j+1) else 0 if i<=8*j else (255 << (8-(i-8*j)))&255 for j in range(32))
    v=bytes((j*13+i*17+1)%256 for j in range(32));return k,v
def canon(h):
    pp=h['parentsByLevel'];work=hx(h['blueWork']).lstrip(b'\0')
    return le(h['version'],2)+le(len(pp))+b''.join(le(len(l))+b''.join(hx(x) for x in l) for l in pp)+b''.join(hx(h[x]) for x in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'])+le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])+le(len(work))+work+hx(h['pruningPoint'])
def blockhash(h):return hashlib.blake2b(canon(h),key=b'BlockHash',digest_size=32).hexdigest()
def quote(b):return '"'+''.join('\\%03o'%x for x in b)+'"'
def pack(kind,text,proto):return subprocess.check_output([proto,f'-I{SCHEMA}',f'--encode=protowire.{kind}','p2p.proto'],input=text.encode('ascii'))
def headwire(h,proto):
    t=' '.join(f'{k}:{h[k]}' for k in ['version','timestamp','bits','nonce','daaScore','blueScore'])
    t+=' '+' '.join(f'{k} {{bytes:{quote(hx(h[k]))}}}' for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint'])
    t+=' blueWork:'+quote(hx(h['blueWork']).lstrip(b'\0'))
    runs=[]
    for i,l in enumerate(h['parentsByLevel'],1):
        if runs and runs[-1][1]==l:runs[-1]=(i,l)
        else:runs.append((i,l))
    for i,ps in runs:t+=' parents {cumulativeLevel:'+str(i)+' '+' '.join(f'parentHashes {{bytes:{quote(hx(x))}}}' for x in ps)+'}'
    return pack('BlockHeader',t,proto)
def mdwire(root,payload,parent,count,proto):return pack('SmtMetadataMessage',f'data:{quote(root+payload+parent)} activeLanesCount:{count}',proto)
def lanewire(rows,proto):
    return pack('SmtLaneChunkMessage',' '.join(f'entries {{data:{quote(k+t)} blueScore:{bs}'+(f' proof:{quote(pr)}' if pr else '')+'}' for k,t,bs,pr in rows),proto)
def arr(b):return '['+','.join(map(str,b))+']'
AP=U/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
MP=P/'active-sequence-state/fixture-manifest.json'

def main():
    p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');p.add_argument('--protoc',default=shutil.which('protoc') or shutil.which('vtkprotoc-pv5.13'));a=p.parse_args();pro=str(Path(a.protoc).resolve(strict=True));m=json.loads(MP.read_text())
    assert sha(AP.read_bytes())==m['archive_sha256']
    with gzip.open(AP,'rt') as f:cfg=json.loads(next(f));hs=[json.loads(next(f))['header'] for _ in range(321)]
    F=cfg['blockrate']['finality_depth'];assert cfg['skip_proof_of_work'] and F==200 and len(m['actual'])==320
    assert all(blockhash(h)==h['hash'] for h in hs)
    by_id={h['hash']:i for i,h in enumerate(hs)};assert len(by_id)==321
    state={0:{}};parentmap={0:0};archive=[];raw_cases=[];full={};gold=[];synthetics={}
    for case in m['actual']:
        i=case['row'];p=case['parent'];r=case['receipt'];h=hs[i];ph=hs[p];parentmap[i]=p;bs=h['blueScore'];assert h['parentsByLevel'][0][0]==ph['hash']
        live={k:v for k,v in state[p].items() if bs-v[1]<=F};assert len(state[p])==r['active_before'] and len(state[p])-len(live)==r['expired']
        for x in r['updates']:live[hx(x['key'])]=(hx(x['tip']),bs)
        assert len(live)==r['active_after'];state[i]=live
        lanes=[(k,t,b) for k,(t,b) in sorted(live.items())];items=[(k,leaf(t,b)) for k,t,b in lanes];root=tree(items);assert root.hex()==r['lanes_root']
        cutoff=bs-F-1;sc=p
        while sc and hs[sc]['blueScore']>cutoff:sc=parentmap[sc]
        sh=hs[sc];assert r['shortcut']==[sh['hash'],sh['blueScore'],sh['acceptedIdMerkleRoot']]
        payload=hx(r['payload_context']);parent=hx(ph['acceptedIdMerkleRoot']);short=hx(sh['acceptedIdMerkleRoot']);want=hx(h['acceptedIdMerkleRoot']);assert seq(root,payload,parent,short)==want==hx(r['sequence'])
        archive.append(dict(row=i,point=h['hash'],parent=p,shortcut=sc,blue_score=bs,root=root.hex(),payload=payload.hex(),parent_seq=parent.hex(),shortcut_seq=short.hex(),sequence=want.hex(),lanes=[dict(key=k.hex(),tip=t.hex(),score=b) for k,t,b in lanes]))
        if i in (1,206,214,233,234,320):
            rows=[(k,t,b,proof(items,k) if j==0 else b'') for j,(k,t,b) in enumerate(lanes)]
            meta=mdwire(root,payload,parent,len(rows),pro);chunk=lanewire(rows,pro);bad_rows=rows[:]
            if len(rows)>1:
                k,t,b,pr=rows[1];bad_rows[1]=(k,bytes([t[0]^1])+t[1:],b,pr)
            else:
                k,t,b,pr=rows[0];bad_rows[0]=(k,bytes([t[0]^1])+t[1:],b,pr)
            k,t,b,pr=rows[0];bad_pr=bytes(pr[:-1])+bytes([pr[-1]^1]);bad_proof_rows=rows[:];bad_proof_rows[0]=(k,t,b,bad_pr)
            bad_score_rows=rows[:];bad_score_rows[0]=(k,t,bs+1,pr)
            full[str(i)]=dict(scope='public Custom450 original header commitment + prior independent mathematical row receipt; reconstructed wire only',point=h['hash'],parent=ph['hash'],shortcut=sh['hash'],genesis=hs[0]['hash'],finality=F,point_wire=headwire(h,pro).hex(),parent_wire=headwire(ph,pro).hex(),shortcut_wire=headwire(sh,pro).hex(),metadata=meta.hex(),chunks=[chunk.hex()],bad_value=lanewire(bad_rows,pro).hex(),bad_proof=lanewire(bad_proof_rows,pro).hex(),bad_score=lanewire(bad_score_rows,pro).hex(),bad_metadata=mdwire(bytes([root[0]^1])+root[1:],payload,parent,len(rows),pro).hex(),bad_parent=mdwire(root,payload,bytes([parent[0]^1])+parent[1:],len(rows),pro).hex(),root=root.hex(),sequence=want.hex(),count=len(rows))
    # Official prior raw SMT oracles (independent top-down) and source test input patterns.
    for r in m['raw_smt']:
        xs=[tuple(map(hx,x)) for x in r['entries']];assert tree(xs).hex()==r['root'];raw_cases.append((sorted(xs),tree(xs)))
    for xs in [[(bytes([1])*32,bytes([2])*32)],[(bytes([1])*32,bytes([2])*32),(bytes([3])*32,bytes([4])*32)],[(Z,bytes([0xaa])*32),(bytes(31)+b'\1',bytes([0xbb])*32)],[(Z,bytes([0xaa])*32),(b'\x80'+bytes(31),bytes([0xbb])*32)]]:raw_cases.append((xs,tree(xs)))
    # Exact upstream cumulative domain-hash golden constants; independent BLAKE3 Python.
    tagtext=(U/'crypto/hashes/src/hashers.rs').read_text();inputs=[b'',b'\1',bytes([5,199,126,44,71,32,82,139,122,217,43,48,52,112,40,209,180,83,139,231,72,48,136,48,168,226,133,7,60,4,160,205]),bytes([42])*64,bytes(8)]
    for tag in ('SeqCommitActiveLeaf','SeqCommitActiveNode'):
        found=re.search(tag+r'::new,\s*&\[(.*?)\],',tagtext,re.S);expected=re.findall(r'"([0-9a-f]{64})"',found.group(1));assert len(expected)==5
        data=b''
        for part,w in zip(inputs,expected):data+=part;assert b3(tag,data).hex()==w;gold.append(dict(tag=tag,data=data.hex(),hash=w))
    # Two synthetic long-flow cases for cryptographic wrapper pacing and empty root.
    for n in (0,11):
        lanes=[(bytes([i])*32,bytes([150+i])*32,1+i%5) for i in range(n)];items=[(k,leaf(t,b)) for k,t,b in lanes];root=tree(items);payload=bytes([7])*32;parent=hx(hs[0]['acceptedIdMerkleRoot']);short=parent;want=seq(root,payload,parent,short)
        h=dict(hs[1]);h.update(blueScore=5,daaScore=4,acceptedIdMerkleRoot=want.hex(),nonce=0);h['hash']=blockhash(h)
        rows=[(k,t,b,proof(items,k) if i==0 else b'') for i,(k,t,b) in enumerate(lanes)]
        synthetics[str(n)]=dict(scope='synthetic count/flow/metadata test, no actual archive accepted header',point=h['hash'],parent=hs[0]['hash'],shortcut=hs[0]['hash'],genesis=hs[0]['hash'],finality=F,point_wire=headwire(h,pro).hex(),parent_wire=headwire(hs[0],pro).hex(),shortcut_wire=headwire(hs[0],pro).hex(),metadata=mdwire(root,payload,parent,n,pro).hex(),chunks=[lanewire([row],pro).hex() for row in rows],bad_value='',bad_proof='',bad_score='',bad_metadata='',bad_parent='',root=root.hex(),sequence=want.hex(),count=n)
    # Official compressed proof format: full inclusion at depth256, collapsed,
    # foreign singleton non-inclusion, empty-tree non-inclusion.
    xs=[(Z,bytes([0xaa])*32),(bytes(31)+b'\1',bytes([0xbb])*32)];pr=proof(xs,Z);assert pr[32]==0
    proofs={'full_key':Z,'full_leaf':xs[0][1],'full_proof':pr,'full_root':tree(xs),'foreign_query':bytes([2])*32,'foreign_proof':bytes(32)+bytes([2,0])+bytes([1])*32+bytes([3])*32,'foreign_root':coll(bytes([1])*32,bytes([3])*32),'empty_proof':bytes([255])*32+b'\0','empty_root':E[256],'single_key':bytes([1])*32,'single_leaf':bytes([3])*32,'single_proof':bytes(32)+bytes([1,0]),'single_root':coll(bytes([1])*32,bytes([3])*32)}
    stress={'sorted_1024':tree([keypair(i) for i in range(1024)]),'max_stack257':tree([highstack(i) for i in range(257)])}
    source=['namespace kaspa.kip21_smt','priv struct FLeaf{key:Vec<u8>,leaf:Vec<u8>}','priv struct FLane{key:Vec<u8>,tip:Vec<u8>,score:u64}','priv struct FArchive{row:u64,root:Vec<u8>,payload:Vec<u8>,parent:Vec<u8>,shortcut:Vec<u8>,seq:Vec<u8>,lanes:Vec<FLane>}','priv struct FFull{pins:ContextPins,point_wire:Vec<u8>,parent_wire:Vec<u8>,shortcut_wire:Vec<u8>,metadata:Vec<u8>,chunks:Vec<Vec<u8>>,bad_value:Vec<u8>,bad_proof:Vec<u8>,bad_score:Vec<u8>,bad_metadata:Vec<u8>,bad_parent:Vec<u8>,root:Vec<u8>,seq:Vec<u8>,count:u64}','priv struct FRaw{rows:Vec<FLeaf>,root:Vec<u8>}']
    A=lambda x:arr(hx(x));L=lambda x: 'FLane{key:'+A(x['key'])+',tip:'+A(x['tip'])+',score:'+str(x['score'])+'}'
    for x in archive:
        source.append(f'priv fn ar{x["row"]}()->FArchive{{FArchive{{row:{x["row"]},root:{A(x["root"])},payload:{A(x["payload"])},parent:{A(x["parent_seq"])},shortcut:{A(x["shortcut_seq"])},seq:{A(x["sequence"])},lanes:[{",".join(L(z) for z in x["lanes"])}]}}}}')
    source.append('priv fn archives()->Vec<FArchive>{['+','.join(f'ar{i}()' for i in range(1,321))+']}')
    for scope,group in [('actual',full),('synthetic',synthetics)]:
        for id,x in group.items():
            pps='ContextPins{point:'+A(x['point'])+',parent:'+A(x['parent'])+',shortcut:'+A(x['shortcut'])+',genesis:'+A(x['genesis'])+',finality:'+str(x['finality'])+'}'
            data=','.join(f'{k}:{A(x[k])}' for k in ['point_wire','parent_wire','shortcut_wire','metadata','bad_value','bad_proof','bad_score','bad_metadata','bad_parent','root'])
            source.append(f'priv fn {scope}_{id}()->FFull{{FFull{{pins:{pps},{data},chunks:[{",".join(A(z) for z in x["chunks"])}],seq:{A(x["sequence"])},count:{x["count"]}}}}}')
    source.append('priv fn raws()->Vec<FRaw>{['+','.join('FRaw{rows:['+','.join('FLeaf{key:'+arr(k)+',leaf:'+arr(v)+'}' for k,v in xs)+'],root:'+arr(rt)+'}' for xs,rt in raw_cases)+']}')
    source.append('priv fn golden_vectors()->bool{'+ '&&'.join('b3(b"'+x['tag']+'",'+A(x['data'])+')=='+A(x['hash']) for x in gold)+'}')
    for k,v in {**proofs,**stress}.items():source.append(f'priv fn fx_{k}()->Vec<u8>{{{arr(v)}}}')
    text='\n'.join(source)+'\n';doc={'scope':'public original Custom450 skip-PoW archived canonical headers and previous independently calculated mathematical active-lane receipts; exact native current KIP21 cryptographic arithmetic, reconstructed protobuf witness not real network snapshot/admission; separate synthetic stress and protocol vectors','archive_sha256':sha(AP.read_bytes()),'prior_sequence_manifest_sha256':sha(MP.read_bytes()),'finality':F,'actual_archive_rows':len(archive),'actual':archive,'actual_full':full,'synthetic_full':synthetics,'raw_smt':[{'rows':[[k.hex(),v.hex()] for k,v in xs],'root':r.hex()} for xs,r in raw_cases],'official_golden':gold,'proofs':{k:v.hex() for k,v in proofs.items()},'stress_roots':{k:v.hex() for k,v in stress.items()},'protoc':subprocess.check_output([pro,'--version'],text=True).strip()}
    jsontext=json.dumps(doc,indent=2)+'\n'
    p206=json.dumps({'scope':'original public Custom450 pruning point row206, exact canonical point/parent/shortcut headers and prior independently reconstructed lane evidence, not original captured network traffic or current authority','archive_sha256':sha(AP.read_bytes()),'prior_sequence_manifest_sha256':sha(MP.read_bytes()),'point_row':206,'case':full['206'],'archived_rows':archive[205]},indent=2)+'\n'
    for p,s in [(D/'core/vectors.blood',text),(D/'FIXTURES.json',jsontext),(D/'ACTUAL-ARCHIVE-P206.json',p206)]:
        if a.write:p.write_text(s)
        else:assert p.read_text()==s,p.name
    print('Independent source: 321 exact canonical original public headers; 320 original archive roots and sequence commits,',len(full),'actual reconstructed archive snapshot wire cases,',len(synthetics),'synthetic flow cases;',len(gold),'exact published golden vectors; two 1024/257 streaming stress roots',flush=True)
if __name__=='__main__':main()
