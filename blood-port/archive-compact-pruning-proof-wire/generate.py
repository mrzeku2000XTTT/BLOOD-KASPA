"""Independent exact descriptor roster + pinned protobuf encoder oracle."""
from pathlib import Path
import hashlib,json,subprocess,sys,runpy
H=Path(__file__).resolve().parent;P=H.parent;ROOT=P.parent
sha=lambda x:hashlib.sha256(x).digest();le=lambda n:int(n).to_bytes(8,'little')
prev=P/'archive-pruning-proof-descriptor-builder'
# Read-only independent builder oracle: execute definitions, not output generation.
text=(prev/'generate.py').read_text().split('seq=[];prev=None')[0]
g={'__file__':str(prev/'generate.py')}
exec(compile(text,str(prev/'generate.py'),'exec'),g)
build=g['build'];ids=g['ids'];headers=g['h'];source=g['data'];color=g['color']
actual_pin=sha(source);assert actual_pin.hex()=='27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2'
receipt=json.load(open(prev/'source-receipt.json'))
# Read exact canonical preimage table from the independently verified source.
raw=[];p=16
for i in range(len(ids)):
    assert source[p:p+32]==ids[i]
    n=int.from_bytes(source[p+33:p+37],'little');p+=37
    raw.append(source[p:p+n]);p+=n
assert p==len(source)
f=P/'peer-header-transport/verify_headers.py'
helper=runpy.run_path(str(f),run_name='compact_archive_proof')
head=lambda i:helper['header_text'](helper['parse_preimage'](raw[i]))
proto=sys.argv[sys.argv.index('--protoc')+1]if '--protoc'in sys.argv else '/usr/bin/vtkprotoc-pv5.13'
schema=ROOT/'protocol/p2p/proto'
def pack(text):return subprocess.check_output([proto,f'-I{schema}','--encode=protowire.KaspadMessage','messages.proto'],input=text.encode('ascii'))
def geom_digest(point,rs):
    d=b'KBSPL001'+le(point)+le(len(rs))
    for lev,rr in enumerate(rs):
        rr=rr['rows'];cc=color(rr,lev);d+=le(len(rr))
        assert max(cc,key=lambda j:(cc[j]['work'],ids[j]))==rr[-1]
        for i in rr:
            r=cc[i];d+=le(i)+le((1<<64)-1 if r['sp']is None else r['sp'])
            d+=le(len(r['blue']))+b''.join(map(le,r['blue']))+le(len(r['red']))+b''.join(map(le,r['red']))+le(r['score'])+r['work'].to_bytes(24,'big')
    return sha(d)
def estimated(i):
    h=headers[i];p=h['parentsByLevel'];runs=[]
    for lev in p:
        if not runs or runs[-1]!=lev:runs.append(lev)
    # Rust request_headers.rs upper estimate, including repeated header tag/len.
    return 5+6+sum(5+36*len(r)+6 for r in runs)+4*36+11+6+11+11+2+(int(h['blueWork'],16).bit_length()+7)//8+11
def fp(p,digest,route,frames):
    return sha(b'KBCPWF01'+actual_pin+digest+ids[p]+le(route)+le(255)+le(len(frames))+b''.join(le(len(x))+x for x in frames))
def one(point,relay,previous,route):
    r=build(point,relay,previous)
    q=next(x for x in receipt['sequence']if x['point']==point)
    assert sum(x['count']for x in r)==q['references']
    assert len({i for x in r for i in x['rows']})==q['unique']
    digest=bytes.fromhex(q['digest']);frames=[]
    for lev in range(254,-1,-1):
        rr=r[lev]['rows']
        assert sum(map(estimated,rr))<=20*1024*1024 and len(rr)<=1024,('actual chunk split',point,lev)
        text=f'response_id: {route} pruningPointProofChunk {{ level: {lev} '+' '.join('chunk { '+head(i)+' }'for i in rr)+' }'
        frames.append(pack(text))
    frames.append(pack(f'response_id: {route} pruningPointProofChunksEnd {{}}'))
    h=headers[point]
    result=dict(point=point,relay=relay,point_id=ids[point].hex(),descriptor=digest.hex(),geometry=geom_digest(point,r).hex(),
        route=route,levels=255,unique=q['unique'],refs=q['references'],chunks=255,frames=len(frames),bytes=sum(map(len,frames)),
        wire_pin=fp(point,digest,route,frames).hex(),point_root=h['utxoCommitment'],point_sequence=h['acceptedIdMerkleRoot'],
        first_frame_sha256=sha(frames[0]).hex(),last_data_frame_sha256=sha(frames[-2]).hex(),done_sha256=sha(frames[-1]).hex())
    print(result,flush=True);return r,result
a,pa=one(206,657,None,91)
b=build(402,855,a)
c,pc=one(602,1052,b,92)
out=dict(scope='Original known retained archival compact descriptor wire projection, not exact historical pruned-store emitted data or captured peer',source_pin=actual_pin.hex(),protoc=subprocess.check_output([proto,'--version'],text=True).strip(),actual=[pa,pc],dependency_pins={str(x.relative_to(P)):sha(x.read_bytes()).hex()for x in [prev/'builder.blood',prev/'source-receipt.json',P/'current-mls-state-gate/mls_gate.blood',P/'scalable-pruning-proof-context/context.blood',P/'peer-pruning-wire-sync/core/wire.blood',P/'archive-pruning-wire-utxo-state/source-receipt.json']},rust_sources={str(x.relative_to(ROOT)):sha(x.read_bytes()).hex()for x in [ROOT/'protocol/p2p/proto/p2p.proto',ROOT/'protocol/p2p/proto/messages.proto',ROOT/'protocol/p2p/src/convert/header.rs',ROOT/'protocol/flows/src/v10/request_pp_proof.rs',ROOT/'protocol/flows/src/v10/request_headers.rs']})
s='namespace kaspa.scalable_proof\n'
for x in [pa,pc]:
    p=x['point']
    for k in ['descriptor','geometry','wire_pin','point_id','point_root','point_sequence','first_frame_sha256','last_data_frame_sha256','done_sha256']:
        s+=f'priv fn wire_expected_{k}_{p}()->Vec<u8>{{['+','.join(map(str,bytes.fromhex(x[k])))+']}\n'
    for k in ['refs','unique','chunks','frames','bytes','route']:
        s+=f'priv fn wire_expected_{k}_{p}()->u64{{'+str(x[k])+'}\n'
def emit(n,t):
    if '--check'in sys.argv:assert (H/n).read_text()==t,n
    else:(H/n).write_text(t)
emit('expected_tests.blood',s);emit('source-receipt.json',json.dumps(out,indent=2)+'\n')
