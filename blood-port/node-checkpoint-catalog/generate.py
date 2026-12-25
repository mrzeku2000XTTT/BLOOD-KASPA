"""Independent byte oracle from pinned public TN10 headers/bodies and archival receipts."""
import gzip,hashlib,json,re
from pathlib import Path
P=Path(__file__).resolve().parent;B=P.parent;A=B/'tn10-window-acquisition'
sha=lambda b:hashlib.sha256(b).digest()
le=lambda v,n:int(v).to_bytes(n,'little')
unhex=bytes.fromhex
zero=b'\0'*32
x=json.loads((A/'source-receipt.json').read_text());fs=x['fixtures']
v=json.loads((B/'cli-replay/public-tn10-same-block/vectors.json').read_text())
f=json.loads(gzip.decompress((B/'tn10-header-bundle-context/public-header-bundle.json.gz').read_bytes()))
m=json.loads((B/'tn10-node-pipeline/fixture-manifest.json').read_text())
assert f['original_batch_sha256']==m['original_batch_sha256']
def hb(h):
    b=le(h['version'],2)+le(len(h['parents']),8)
    for p in h['parents']:b+=le(len(p['parentHashes']),8)+b''.join(unhex(x)for x in p['parentHashes'])
    b+=b''.join(unhex(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
    b+=le(h['timestamp'],8)+le(h['bits'],4)+le(h['nonce'],8)+le(h['daaScore'],8)+le(h['blueScore'],8)
    work=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0')
    return b+le(len(work),8)+work+unhex(h['pruningPoint'])
headers=[(unhex(r['id']),hb(r['header']))for r in f['rows']]
assert len(headers)==251
for i,(id,raw)in enumerate(headers):
    assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==id
    if i<len(v): assert (id,raw)==(unhex(v[i]['hash']),unhex(v[i]['header_hex']))
fullpin=sha(b'KBTN1001'+le(len(headers),8)+b''.join(i+le(len(r),8)+r for i,r in headers))
assert fullpin.hex()==m['bundle_pin']
t=(A/'oracle_tests.blood').read_text()+(A/'native_fixture_tests.blood').read_text()
def fixture(n):return unhex(re.search(r'fn '+n+r'\(\)->Vec<u8>\{unhex\(b"([0-9a-f]+)"\)',t).group(1))
def object(orig,k,pin,row,route=0,wire=b'',page=255):
    id,raw=headers[orig];body=[] if k==1 else [unhex(t)for t in v[orig]['tx_preimages']]
    if k!=1:assert sha(b'BTN10BODY1'+id+le(len(body),8)+b''.join(le(len(t),8)+t for t in body)).hex()==m['body_rows'][orig]['digest']
    o=b'KBCAND01'+bytes([k])+le(row,8)+le(route,4)+pin+id+le(len(raw),4)+le(len(body),2)+le(len(wire),4)+raw+b''.join(le(len(t),4)+t for t in body)+wire
    o+=sha(o);d=sha(o);key=id+bytes([k])+pin+le(route,4)
    e=id+bytes([k])+pin+le(row,8)+le(route,4)+d+le(len(o),4)
    index=d+id+bytes([k])+pin+le(row,8)+le(route,4)+bytes([page])
    return key,e,d,index
def page_item(i,k):return object(i,k,fullpin,i,page=headers[i][0][0]>>4)
def cat(items,rev,prev):
    b=b'KBCAT001'+le(rev,8)+prev+zero*4+b'\0'*25+le(len(items),2)+b''.join(t[1]for t in sorted(items));return sha(b+sha(b))
def sync_item(name,i,k,route=0,wire=b'',orig=None):
    return object(fs[name]['rows'][i]if orig is None else orig,k,unhex(fs[name]['source_pin']),2**64-1 if k==3 else i,route,wire)
p0=[page_item(i,1)for i in range(251)]
p1=p0+[page_item(i,2)for i in range(10)]
def descriptors(items,old=None):
    ds=[]
    for j in range(16):
        s=[i for i in items if i[3][-1]==j]
        rev=0 if old is None else old[j]['rev'];p=zero if old is None else unhex(old[j]['digest'])
        if old is not None and len(s)==old[j]['count']:ds.append(old[j]);continue
        if old is not None:rev+=1
        d=cat(s,rev,p)
        ds.append(dict(rev=rev,count=len(s),digest=d.hex()))
    return ds
D0=descriptors(p0);D1=descriptors(p1,D0)
assert max(x['count']for x in D1)<=64
add=[[sync_item('initial8',0,1)],[sync_item('initial8',0,2)],
     [sync_item('initial8',0,3,400,fixture('good7'),7)],
     [sync_item('expanded78',0,2),sync_item('expanded78',1,2)],[],
     [sync_item('resumed78',0,3,402,fixture('new_route6'),6)],
     [sync_item('expanded678',j,2)for j in range(3)]]
archive=json.loads((B/'archive-indexed-persistent-state/oracle.json').read_text())['generations']
sync=json.loads((B/'tn10-sync-progress-store/oracle.json').read_text())
am=[0,1,1,2,2,3,3]
result=[];previous=zero;ss=[]
for j,aidx in enumerate(am):
    ar=archive[aidx];sy=sync[j];ds=D0 if j==0 else D1;ss+=add[j]
    assert len(ss)==sy['count']
    ix={i[2]:i[3]for i in (p0 if j==0 else p1)}
    for i in ss:ix.setdefault(i[2],i[3])
    ih=sha(b'KBGIDX01'+le(len(ix),8)+b''.join(x[1]for x in sorted(ix.items())))
    b=b'KBGLCAT1'+le(j,8)+previous+le(ar['revision'],8)+le(ar['row'],8)+le(ar['count'],8)+unhex(ar['manifest'])+unhex(ar['root'])
    b+=le(sy['revision'],8)+le(sy['count'],8)+unhex(sy['generation'])+unhex(sy['catalog'])+unhex(sy['checkpoint_pin'])
    b+=b''.join(le(d['rev'],8)+le(d['count'],2)+unhex(d['digest'])for d in ds)+le(len(ix),8)+ih
    assert len(b)==960
    b+=sha(b);previous=sha(b)
    result.append(dict(revision=j,digest=previous.hex(),archive=ar['manifest'],archive_row=ar['row'],archive_root=ar['root'],sync=sy['generation'],index_count=len(ix),index_digest=ih.hex(),pages=ds))
(P/'oracle.json').write_text(json.dumps(dict(source_pin=fullpin.hex(),source_count=251,generations=result),indent=2)+'\n')
arr=lambda a:'['+','.join(map(str,a))+']'
lines=['namespace kaspa.node_checkpoint_catalog']
for k in ('digest','archive','sync','index_digest'):
    lines.append('priv fn expected_'+k+'()->Vec<Vec<u8>>{['+','.join(arr(unhex(o[k]))for o in result)+']}')
for k in ('index_count','archive_row'):
    lines.append('priv fn expected_'+k+'()->Vec<u64>{'+arr([o[k]for o in result])+'}')
lines.append('priv fn expected_pages()->Vec<Vec<Vec<u8>>>{['+','.join('['+','.join(arr(unhex(p['digest']))for p in o['pages'])+']'for o in result)+']}')
(P/'oracle.blood').write_text('\n'.join(lines)+'\n')
print('pages', [x['count']for x in D1], 'global', [(x['revision'],x['index_count'],x['digest'][:12])for x in result])
