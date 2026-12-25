"""Independent exact phase/tape/catalogue/manifest oracle, pinned public fixtures."""
import json,hashlib,re
from pathlib import Path
P=Path(__file__).resolve().parent;B=P.parent;A=B/'tn10-window-acquisition'
sha=lambda b:hashlib.sha256(b).digest()
le=lambda v,n:v.to_bytes(n,'little')
v=json.loads((B/'cli-replay/public-tn10-same-block/vectors.json').read_text())
x=json.loads((A/'source-receipt.json').read_text());fs=x['fixtures']
t0=(A/'oracle_tests.blood').read_text();t1=(A/'native_fixture_tests.blood').read_text()
def fixture(name):return bytes.fromhex(re.search(r'fn '+name+r'\(\)->Vec<u8>\{unhex\(b"([0-9a-f]+)"\)',t0+t1).group(1))
w7=fixture('good7');w6=fixture('new_route6')
assert sha(w6).hex()==x['rerouted6']['wire_sha256']
source_pin=lambda n:bytes.fromhex(fs[n]['source_pin'])
def header(i):
    r=v[i];raw=bytes.fromhex(r['header_hex']);id=bytes.fromhex(r['hash']);assert hashlib.blake2b(raw,digest_size=32,key=b'BlockHash').digest()==id
    return raw,id
def source(n):
    rows=fs[n]['rows'];d=[]
    for i in rows:
        raw,id=header(i);d.append(id+le(len(raw),4)+raw)
    pin=sha(b'KBTN1001'+le(len(rows),8)+b''.join(header(i)[1]+le(len(header(i)[0]),8)+header(i)[0]for i in rows))
    assert pin==source_pin(n)
    return b'KBSRC001'+pin+le(1798150300000,8)+le(len(rows),2)+b''.join(d)
def obj(name,idx,k,route=0,wire=b'',orig=None):
    i=fs[name]['rows'][idx] if orig is None else orig
    raw,id=header(i);pin=source_pin(name);body=[] if k==1 else [bytes.fromhex(a)for a in v[i]['tx_preimages']]
    row=2**64-1 if k==3 else idx
    o=b'KBCAND01'+bytes([k])+le(row,8)+le(route,4)+pin+id+le(len(raw),4)+le(len(body),2)+le(len(wire),4)+raw+b''.join(le(len(t),4)+t for t in body)+wire
    o+=sha(o)
    key=id+bytes([k])+pin+le(route,4)
    e=id+bytes([k])+pin+le(row,8)+le(route,4)+sha(o)+le(len(o),4);assert len(e)==113
    return key,e
def cat(items,rev,prev):
    b=b'KBCAT001'+le(rev,8)+prev+b'\0'*153+le(len(items),2)+b''.join(e for _,e in sorted(items.items()));return sha(b+sha(b))
def event(tag,data):return bytes([tag])+le(len(data),4)+data
target=header(8)[1]
body8=[bytes.fromhex(a)for a in v[8]['tx_preimages']]
events=[event(1,target+le(1,8)+le(400,4)+source('initial8')),
event(2,le(0,8)+le(len(body8),2)+b''.join(le(len(t),4)+t for t in body8)),event(3,w7),
event(4,le(401,4)+source('expanded78')),event(5,le(402,4)),event(3,w6),event(4,le(403,4)+source('expanded678'))]
add=[[obj('initial8',0,1)],[obj('initial8',0,2)],[obj('initial8',0,3,400,w7,7)],
[obj('expanded78',0,2),obj('expanded78',1,2)],[],[obj('resumed78',0,3,402,w6,6)],
[obj('expanded678',j,2)for j in range(3)]]
scenarios=['initial8','initial8','initial8','expanded78','resumed78','resumed78','expanded678']
items={};catpin=b'\0'*32;catrev=-1;prev=b'\0'*32;result=[]
for j,name in enumerate(scenarios):
    f=fs[name];c=f['conditional_context'];wire=(A/'fixtures'/f'{name}.bin').read_bytes()[128:]
    assert sha(wire).hex()==f['checkpoint_pin']
    for k,e in add[j]:
        assert k not in items;items[k]=e
    if add[j]:catrev+=1;catpin=cat(items,catrev,catpin)
    pending=int(j in (2,5));high=f['route_high_water'];routes=[(high-len(f['missing_direct'])+1+i,bytes.fromhex(d),pending)for i,d in enumerate(f['missing_direct'])]
    bodycount=[0,1,1,2,2,2,3][j]
    ev=b'KBSYEV01'+source_pin(name)+target+bytes.fromhex(f['checkpoint_pin'])+le(high,4)+le(pending,2)+le(f['rows'].index(8),2)+le(len(f['rows']),2)+le(c['links'],2)+header(f['rows'][c['anchor']])[1]+le(c['daa_deficit'],8)+le(c['min_deficit'],8)+le(c['pmt_deficit'],8)+le(bodycount,2)+le(bodycount,2)+le(0,8)+le(len(routes),2)+b''.join(le(r,4)+d+bytes([s])for r,d,s in routes)+le(len(wire),4)+wire
    tape=b'KBSYNCT1'+le(j+1,2)+b''.join(events[:j+1])
    m=b'KBSYNC01'+le(j,8)+prev+catpin+le(len(items),2)+le(len(tape),4)+le(len(ev),4)+tape+ev;m+=sha(m);prev=sha(m)
    result.append(dict(revision=j,scenario=name,checkpoint_pin=f['checkpoint_pin'],catalog=catpin.hex(),generation=prev.hex(),tape=sha(tape).hex(),phase_evidence=sha(ev).hex(),count=len(items),routes=[dict(route=r,id=d.hex(),staged=bool(s))for r,d,s in routes],high_water=high))
(P/'oracle.json').write_text(json.dumps(result,indent=2)+'\n')
arr=lambda a:'['+','.join(map(str,a))+']'
lines=['namespace kaspa.tn10_sync_progress']
for field in ('generation','catalog','tape','phase_evidence','checkpoint_pin'):
    lines.append(f'fn expected_{field}()->Vec<Vec<u8>>{{['+','.join(arr(bytes.fromhex(a[field]))for a in result)+']}')
lines.append('fn expected_counts()->Vec<u64>{'+arr([r['count']for r in result])+'}')
(P/'oracle.blood').write_text('\n'.join(lines)+'\n')
print([(a['revision'],a['count'],a['high_water'],a['generation'][:12])for a in result])
