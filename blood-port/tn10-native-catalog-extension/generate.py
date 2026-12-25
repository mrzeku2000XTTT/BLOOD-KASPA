"""Rebuild original observed current headers/bodies, independent routes, and durable generation receipts.
New protobuf responses are offline reconstructed from the pinned public source,
not observed network packets, newly mined headers, or missing history.
"""
import argparse,hashlib,json,re
from pathlib import Path
HERE=Path(__file__).resolve().parent;P=HERE.parent
sha=lambda b:hashlib.sha256(b).digest()
le=lambda n,w=8:int(n).to_bytes(w,'little')
hx=bytes.fromhex
zero=b'\0'*32
# Reuse only the read-only setup/definition portions of the prior audited
# independent fixture generators. Their artifact-write loops are NOT executed.
A=P/'tn10-window-acquisition/generate.py'; a={'__file__':str(A)}
exec(compile(A.read_text().split('fixture_specs=')[0],str(A),'exec'),a)
R=P/'tn10-frontier-relay-intake/generate.py'; r={'__file__':str(R)}
exec(compile(R.read_text().split('# actual original multi-row/candidate pool.')[0],str(R),'exec'),r)
# Original official v2.3.0 protobuf definitions included verbatim for
# the public source-only checkout; verify against the earlier source receipt.
schema_pin=json.loads((P/'tn10-frontier-relay-intake/source-receipt.json').read_text())['rust_sources']
for name in ('messages.proto','p2p.proto'):
    assert sha((HERE/'proto'/name).read_bytes()).hex()==schema_pin['protocol/p2p/proto/'+name]
r['PROTO']=HERE/'proto'
raw=a['raw'];blocks=r['blocks'];v=r['v']
byid={x['id']:j for j,x in enumerate(raw)}
pools=[[8],[7,8],[6,7,8],[4,5,6,7,8],list(range(1,9)),list(range(9))]
pins=[a['source_pin']([raw[i]for i in q]) for q in pools]
def header(i):return a['header'](raw[i]['header']),hx(raw[i]['id'])
def source(k):return b'KBSRC001'+pins[k]+le(1798150300000)+le(len(pools[k]),2)+b''.join(header(i)[1]+le(len(header(i)[0]),4)+header(i)[0]for i in pools[k])
def routes(k,first):
    rows=pools[k];known={raw[i]['id'] for i in rows};direct={};affected={}
    for i in rows:
        h=raw[i]['header']
        for p in h['parents'][0]['parentHashes']:
            if p not in known:direct[p]=True
        for p in set(sum((x['parentHashes']for x in h['parents']),[])+[h['pruningPoint']]):
            if p not in known:affected.setdefault(p,i)
    return [(first+j,hx(p))for j,p in enumerate(sorted(direct,key=lambda z:(affected[z],hx(z))))]
assert [(r0,byid[id.hex()])for r0,id in routes(2,403)]==[(403,4),(404,5)]
assert [(r0,byid[id.hex()])for r0,id in routes(3,405)]==[(405,3),(406,1),(407,2)]
assert [(r0,byid[id.hex()])for r0,id in routes(4,408) if id.hex()in byid]==[(411,0)]
# Pinned official protobuf encoder. Full original source transactions have
# been rechecked against the independent canonical preimage and Merkle oracle above.
wire={i:r['reply'](i,i,route)for route,i in [(403,4),(404,5),(405,3),(406,1),(407,2),(411,0)]}
wire[7]=a['good7'];wire[6]=a['routed6']
body8=[hx(x)for x in v[8]['tx_preimages']]
target=header(8)[1]
def event(tag,data):return bytes([tag])+le(len(data),4)+data
def obj(k,orig,kind,route=0,w=b''):
    h,d=header(orig);p=pins[k]
    body=[] if kind==1 else [hx(x)for x in v[orig]['tx_preimages']]
    row=(2**64-1)if kind==3 else pools[k].index(orig)
    o=b'KBCAND01'+bytes([kind])+le(row)+le(route,4)+p+d+le(len(h),4)+le(len(body),2)+le(len(w),4)+h+b''.join(le(len(t),4)+t for t in body)+w;o+=sha(o)
    key=d+bytes([kind])+p+le(route,4)
    entry=d+bytes([kind])+p+le(row)+le(route,4)+sha(o)+le(len(o),4)
    assert len(entry)==113
    return key,entry
def cat(items,rev,prev):
    b=b'KBCAT001'+le(rev)+prev+bytes(153)+le(len(items),2)+b''.join(e for _,e in sorted(items.items()))
    return sha(b+sha(b))
def rbody(k,orig,route):return obj(k,orig,3,route,wire[orig])
def allb(k):return [obj(k,j,2)for j in pools[k]]
def receive(k,orig,route):return (event(3,wire[orig]),[rbody(k,orig,route)])
def expand(k,next_route):return (event(4,le(next_route,4)+source(k)),allb(k))
entries=[
 (event(1,target+le(1)+le(400,4)+source(0)),[obj(0,8,1)]),
 (event(2,le(0)+le(len(body8),2)+b''.join(le(len(t),4)+t for t in body8)),[obj(0,8,2)]),
 receive(0,7,400),expand(1,401),(event(5,le(402,4)),[]),receive(1,6,402),expand(2,403),
 receive(2,4,403),receive(2,5,404),expand(3,405),receive(3,3,405),receive(3,1,406),receive(3,2,407),expand(4,408),receive(4,0,411),expand(5,413),
]
# Explicit original phase/route pin: no inferred live peer sessions.
phases=[
 (0,400,[],0),(0,400,[],1),(0,400,[400],1),(1,401,[],2),(1,402,[],2),(1,402,[402],2),
 (2,403,[],3),(2,403,[403],3),(2,403,[403,404],3),(3,405,[],5),(3,405,[405],5),(3,405,[405,406],5),
 (3,405,[405,406,407],5),(4,408,[],8),(4,408,[411],8),(5,413,[],9)]
assert len(entries)==len(phases)
prev=zero;catpin=zero;catrev=-1;items={};records=[]
# Existing pinned independent page fixture and archive WAL receipts. Read-only
# definitions/checks prefix; no original package output files are rewritten.
G=P/'node-checkpoint-catalog/generate.py';g={'__file__':str(G)}
exec(compile(G.read_text().split('add=[[sync_item')[0],str(G),'exec'),g)
Aarchive=json.loads((P/'archive-indexed-persistent-state/oracle.json').read_text())['generations']
global_prev=zero
old=json.loads((P/'tn10-sync-progress-store/oracle.json').read_text())
def input_refs(k,n):
    return sum(len(t['inputs'])for i in pools[k][:n]for t in blocks[i]['transactions']) if n else 0
for j,(k,first,staged,count)in enumerate(phases):
    ev,adds=entries[j]
    for key,e in adds:
        assert key not in items;(items.__setitem__(key,e))
    if adds:catrev+=1;catpin=cat(items,catrev,catpin)
    src,b,context,missing=a['checkpoint']([raw[i]for i in pools[k]],target.hex());assert src==pins[k]
    rs=routes(k,first);high=rs[-1][0]if rs else first-1
    assert all(rr in [t[0]for t in rs]for rr in staged)
    data=b'KBSYEV01'+src+target+sha(b)+le(high,4)+le(len(staged),2)+le(pools[k].index(8),2)+le(len(pools[k]),2)+le(context['links'],2)+header(pools[k][context['anchor']])[1]
    data+=le(context['daa_deficit'])+le(context['min_deficit'])+le(context['pmt_deficit'])+le(count,2)+le(count,2)+le(input_refs(k,count))+le(len(rs),2)
    data+=b''.join(le(rr,4)+id+bytes([rr in staged])for rr,id in rs)+le(len(b),4)+b
    tape=b'KBSYNCT1'+le(j+1,2)+b''.join(x[0]for x in entries[:j+1])
    m=b'KBSYNC01'+le(j)+prev+catpin+le(len(items),2)+le(len(tape),4)+le(len(data),4)+tape+data;m+=sha(m);prev=sha(m)
    out=dict(revision=j,source_pin=src.hex(),source_rows=pools[k],checkpoint_pin=sha(b).hex(),catalog=catpin.hex(),generation=prev.hex(),tape=sha(tape).hex(),phase_evidence=sha(data).hex(),count=len(items),
      routes=[dict(route=rr,id=id.hex(),original_row=byid.get(id.hex()),staged=rr in staged)for rr,id in rs],high_water=high,source_count=len(pools[k]),staged=len(staged),isolated_bodies=count,input_refs=input_refs(k,count),suffix_links=context['links'],daa=context['daa'],pmt=context['pmt'],daa_deficit=context['daa_deficit'],pmt_deficit=context['pmt_deficit'])
    if j<7:
        for field in ['generation','tape','catalog','phase_evidence','checkpoint_pin','count','high_water']:assert out[field]==old[j][field],(j,field,out[field],old[j][field])
    pages=g['D0'] if j==0 else g['D1'];paged=g['p0'] if j==0 else g['p1']
    idx={i[2]:i[3]for i in paged}
    for _,e in items.items():
        d=e[77:109];idx.setdefault(d,d+e[:77]+bytes([255]))
    index_digest=sha(b'KBGIDX01'+le(len(idx))+b''.join(z[1]for z in sorted(idx.items())))
    ar=Aarchive[0 if j==0 else 1]
    gb=b'KBGLCAT1'+le(j)+global_prev+le(ar['revision'])+le(ar['row'])+le(ar['count'])+hx(ar['manifest'])+hx(ar['root'])
    gb+=le(j)+le(len(items))+prev+catpin+sha(b)+b''.join(le(x['rev'])+le(x['count'],2)+hx(x['digest'])for x in pages)+le(len(idx))+index_digest
    assert len(gb)==960;gb+=sha(gb);global_prev=sha(gb)
    # Previously independently verified e.g. old g0..2 are byte identical.
    if j<=2:assert global_prev.hex()==json.loads((P/'node-checkpoint-catalog/oracle.json').read_text())['generations'][j]['digest']
    out.update(global_digest=global_prev.hex(),global_index_digest=index_digest.hex(),global_count=len(idx),archive_row=ar['row'],archive_digest=ar['manifest'],archive_root=ar['root'])
    records.append(out)
# Input file for actual generic dynamic native acquisition CLI.
roster=b'KBNACQ01'+le(len(pools),2)+b''.join(source(k)[8:]for k in range(len(pools)))
files={'expanded.roster':roster}
for j,w in wire.items():files[f'reply{j}.wire']=w
files['body8.bin']=b'KBNBODY1'+le(len(body8),2)+b''.join(le(len(x),4)+x for x in body8)
def fn(name,body):return f'priv fn {name}()->Vec<u8>{{unhex(b"{body.hex()}")}}\n'
def rows(k):
    return f'priv fn pool{k}()->Vec<kaspa.tn10_bundle.Input>{{['+','.join(f'kaspa.tn10_bundle.Input{{id:unhex(b"{header(i)[1].hex()}"),preimage:unhex(b"{header(i)[0].hex()}")}}'for i in pools[k])+']}\n'
def arr(a):return '['+','.join(map(str,a))+']'
text='namespace kaspa.tn10_native_catalog_extension\n'
for k,p in enumerate(pins):text+=fn(f'pool{k}_pin',p)+rows(k)
for i,w in wire.items():text+=fn(f'reply{i}',w)
for field in ['generation','tape','catalog','phase_evidence','checkpoint_pin','global_digest','global_index_digest','archive_digest','archive_root']:
    text+='priv fn expected_'+field+'()->Vec<Vec<u8>>{['+','.join(arr(hx(o[field]))for o in records)+']}\n'
for field in ['count','high_water','source_count','staged','isolated_bodies','input_refs','suffix_links','daa_deficit','pmt_deficit','global_count','archive_row']:
    text+='priv fn expected_'+field+'()->Vec<u64>{'+arr([o[field]for o in records])+'}\n'
for field in ('daa','pmt'):
    text+='priv fn expected_'+field+'()->Vec<u64>{'+arr([len(o[field])for o in records])+'}\n'
text+='priv fn expected_route_ids()->Vec<Vec<Vec<u8>>>{['+','.join('['+','.join(arr(hx(z['id']))for z in o['routes'])+']'for o in records)+']}\n'
text+='priv fn expected_routes()->Vec<Vec<u32>>{['+','.join(arr([z['route']for z in o['routes']])for o in records)+']}\n'
text+='priv fn expected_staged_routes()->Vec<Vec<u32>>{['+','.join(arr([z['route']for z in o['routes'] if z['staged']])for o in records)+']}\n'
manifest=dict(scope='Offline reconstructed protobuf envelopes with exact original public observed header/body data and fresh explicit route metadata. No live history/admission.',pools=[dict(rows=q,pin=p.hex())for q,p in zip(pools,pins)],files={k:dict(bytes=len(x),sha256=sha(x).hex())for k,x in files.items()},generations=records,
 sources={str(x.relative_to(P)):sha(x.read_bytes()).hex()for x in (A,R,P/'tn10-window-acquisition/source-receipt.json',P/'tn10-sync-progress-store/oracle.json',P/'cli-replay/public-tn10-same-block/vectors.json',P/'cli-replay/public-tn10-same-block/source.json')})
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--emit',type=Path);p.add_argument('--source',type=Path);args=p.parse_args()
data=json.dumps(manifest,indent=2)+'\n'
if args.check:assert (HERE/'fixture-manifest.json').read_text()==data
else:(HERE/'fixture-manifest.json').write_text(data)
if args.emit:
    args.emit.mkdir(parents=True,exist_ok=True)
    for k,x in files.items():(args.emit/k).write_bytes(x)
if args.source:
    (args.source/'extended_oracle.blood').write_text(text)
print('Original source pools:',[(q,p.hex()[:16])for q,p in zip(pools,pins)])
print('Extended generations:',[(o['revision'],o['source_count'],o['count'],o['high_water'],o['suffix_links'],o['generation'][:12])for o in records])
