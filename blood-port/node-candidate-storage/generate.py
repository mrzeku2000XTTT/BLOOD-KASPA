"""Independent candidate/cat receipt bytes from already verified public vectors."""
import hashlib,json,re
from pathlib import Path
P=Path(__file__).resolve().parent;B=P.parent
h=lambda x:hashlib.sha256(x).digest()
le=lambda a,n:a.to_bytes(n,'little')
rows=json.loads((B/'cli-replay/public-tn10-same-block/vectors.json').read_text())
m=json.loads((B/'tn10-node-pipeline/fixture-manifest.json').read_text())
relay=json.loads((B/'tn10-frontier-relay-intake/source-receipt.json').read_text())
relay_source=(B/'tn10-frontier-relay-intake/oracle_tests.blood').read_text()
wire=bytes.fromhex(re.search(r'fn good7\(\)->Vec<u8>\{unhex\(b"([0-9a-f]+)"\)',relay_source).group(1))
assert h(wire).hex()==relay['wire']['good7']['sha256']
assert m['original_batch_sha256']==relay['original_batch_sha256']
pin=bytes.fromhex(m['bundle_pin']);rpin=bytes.fromhex(relay['source_pins']['8'])
def object(row,k,source_pin=None,local_row=None):
    v=rows[row];ident=bytes.fromhex(v['hash']);header=bytes.fromhex(v['header_hex'])
    assert hashlib.blake2b(header,digest_size=32,key=b'BlockHash').digest()==ident
    body=[] if k==1 else [bytes.fromhex(x) for x in v['tx_preimages']]
    w=wire if k==3 else b'';route=400 if k==3 else 0;rp=rpin if k==3 else (source_pin or pin);ord=(2**64-1 if k==3 else (row if local_row is None else local_row))
    body_digest=h(b'BTN10BODY1'+ident+le(len(body),8)+b''.join(le(len(b),8)+b for b in body))
    if k!=1:assert m['body_rows'][row]['digest']==body_digest.hex()
    a=b'KBCAND01'+bytes([k])+le(ord,8)+le(route,4)+rp+ident+le(len(header),4)+le(len(body),2)+le(len(w),4)+header+b''.join(le(len(b),4)+b for b in body)+w
    a+=h(a)
    key=ident+bytes([k])+rp+le(route,4)
    e=ident+bytes([k])+rp+le(ord,8)+le(route,4)+h(a)+le(len(a),4);assert len(e)==113
    return key,e,a,dict(row=row,kind=k,id=ident.hex(),digest=h(a).hex(),length=len(a))
def manifest(items,rev,prev):
    es=sorted(items,key=lambda x:x[0]);a=b'KBCAT001'+le(rev,8)+prev+b'\0'*153+le(len(es),2)+b''.join(v[1]for v in es);a+=h(a)
    return a,[v[3]for v in es]
first=[object(0,1),object(7,3)]
second=first+[object(i,2) for i in range(10)]
a,e0=manifest(first,0,b'\0'*32);b,e1=manifest(second,1,h(a))
r2=rows[2];raw2=bytes.fromhex(r2['header_hex'])
pin2=h(b'KBTN1001'+le(1,8)+bytes.fromhex(r2['hash'])+le(len(raw2),8)+raw2)
crash0=[object(2,1,pin2,0)]
crash1=crash0+[object(2,2,pin2,0),object(7,3)]
ca,ce0=manifest(crash0,0,b'\0'*32);cb,ce1=manifest(crash1,1,h(ca))
result={'source_sha256':m['original_batch_sha256'],'generations':[dict(revision=0,hash=h(a).hex(),length=len(a),entries=e0),dict(revision=1,hash=h(b).hex(),length=len(b),entries=e1)],
        'crash_generations':[dict(revision=0,hash=h(ca).hex(),entries=ce0),dict(revision=1,hash=h(cb).hex(),entries=ce1)]}
(P/'oracle.json').write_text(json.dumps(result,indent=2)+'\n')
arr=lambda a:'['+','.join(map(str,a))+']'
lines=['namespace kaspa.node_candidates']
for j,(v,es) in enumerate([(a,e0),(b,e1)]):
    lines.append(f'fn digest{j}()->Vec<u8>{{{arr(h(v))}}}')
    lines.append(f'fn items{j}()->Vec<Vec<u8>>{{['+','.join(arr(bytes.fromhex(e['digest']))for e in es)+']}')
for j,v in enumerate((ca,cb)):lines.append(f'fn crash_digest{j}()->Vec<u8>{{{arr(h(v))}}}')
(P/'oracle.blood').write_text('\n'.join(lines)+'\n')
print('catalogue digests',h(a).hex(),h(b).hex())
