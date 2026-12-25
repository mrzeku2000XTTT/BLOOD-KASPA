"""Independent physical serialization oracle from pinned original public data."""
import hashlib,json,zlib,struct,re
from pathlib import Path
P=Path(__file__).resolve().parent; B=P.parent
sha=lambda a:hashlib.sha256(a).digest()
le=lambda a,n:a.to_bytes(n,'little')
arc=(B.parent/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz').read_bytes()
assert sha(arc).hex()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
later=json.loads((B/'historical-transaction-replay-later/source-receipt.json').read_text())['Custom450']
ctx=json.loads((B/'archive-context-windows/source-receipt.json').read_text())
large=json.loads((B/'historical-large-state-replay/source-receipt.json').read_text())
native=(B/'historical-large-state-replay/native-full-tests.blood.native').read_text()
def hi(h):
    p=10
    for i in range(int.from_bytes(h[2:10],'little')):
        n=int.from_bytes(h[p:p+8],'little');p+=8+32*n
    return hashlib.blake2b(h,digest_size=32,key=b'BlockHash').digest(),h[p+32:p+64],h[p+64:p+96]
def rows(row,scope):
    if scope==1:
        r=later['steps'][str(row)];raw=bytes.fromhex(ctx['source_rows'][row-1]['header_preimage'])
        id,seq,root=hi(raw);assert id.hex()==r['header']==ctx['source_rows'][row-1]['id'];assert root.hex()==r['root']
    else:
        r=large['selected_seed'] if row==644 else large['first_accepting_child']
        raw=bytes.fromhex(re.search(r'fn archived_'+str(row)+r'\(\).*?header:hex_bytes\("([0-9a-f]+)"\)',native).group(1))
        id,seq,root=hi(raw);assert root.hex()==r['root']
    groups=[{}for _ in range(16)]
    for a in r['rows']:
        k=bytes.fromhex(a['id']);n=a['index'];key=b'\x1b'+k+le(n,max(1,(n.bit_length()+7)//8))
        s=bytes.fromhex(a['script']);v=struct.pack('<QHQ',a['value'],a['version'],len(s))+s+struct.pack('<QB',a['daa'],a['coinbase'])+b'\0'
        assert key not in groups[k[0]>>4];groups[k[0]>>4][key]=v
    return id,root,seq,groups
def crc(x):return le(zlib.crc32(x)&0xffffffff,4)
def seal(x):return x+crc(x)
def emit(d):return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(d.items()))
def image(d,rev):return seal(b'KBP10DB!'+b'\1'+le(rev,8)+le(len(d),4)+emit(d))
def wal(a,b,old,new,rev):
    header=seal(b'KBPWAL01'+le(rev-1 if rev else 0,8)+crc(a[:-4]))
    if rev==0:return header
    rem={k:v for k,v in old.items() if new.get(k)!=v}
    add={k:v for k,v in new.items() if old.get(k)!=v}
    body=le(rev-1,8)+le(rev,8)+crc(a[:-4])+crc(b[:-4])+le(len(rem),2)+le(len(add),2)+le(len(b),4)+emit(rem)+emit(add)+b
    frame=seal(seal(b'FRM1'+le(len(body),4))+body)
    return header+bytes(y for x in frame for y in (0xa0|(x>>4),0xa0|(x&15)))
def sequence(tips,scope):
    prev=b'\0'*32;old=None;out=[]
    for rev,row in enumerate(tips):
        id,root,seq,groups=rows(row,scope);entries=[];images=[];sizes=[];changes=[]
        for i,g in enumerate(groups):
            prior=g if old is None else old[i]
            a=image(prior,max(0,rev-1));b=image(g,rev)
            log=wal(a,b,prior,g,rev);obj=b'KBBREDO1'+le(len(a),4)+le(len(log),4)+a+log
            entries.append(le(len(g),2)+sha(obj)+le(len(obj),4));images.append(sha(b).hex());sizes.append(len(obj))
            changes.append([sum(prior.get(k)!=v for k,v in g.items()),sum(g.get(k)!=v for k,v in prior.items())])
        n=sum(map(len,groups));m=b'KBBSH001'+le(rev,8)+bytes([scope])+le(row,8)+id+root+seq+le(n,8)+prev+b''.join(entries)
        m+=sha(m);assert len(m)==801
        prev=sha(m);old=groups
        out.append(dict(row=row,revision=rev,id=id.hex(),root=root.hex(),sequence=seq.hex(),count=n,counts=list(map(len,groups)),manifest=prev.hex(),image_digests=images,objects_bytes=sum(sizes),max_object=max(sizes),diff_counts=changes))
    return out
result={'archive_sha256':sha(arc).hex(),'history':sequence([314,316,318,320,316,320],1),'large':sequence([644,645,644,645],2)}
(P/'oracle.json').write_text(json.dumps(result,indent=2)+'\n')
a=lambda v:'['+','.join(map(str,v))+']'
hexvec=lambda h:a(bytes.fromhex(h))
l=['namespace kaspa.archive_shards']
for k in ['history','large']:
    s=result[k]
    l.append(f'fn {k}_tips()->Vec<u64>{{{a([v["row"] for v in s])}}}')
    l.append(f'fn {k}_counts()->Vec<u64>{{{a([v["count"] for v in s])}}}')
    l.append(f'fn {k}_manifests()->Vec<Vec<u8>>{{['+','.join(hexvec(v['manifest'])for v in s)+']}')
    l.append(f'fn {k}_roots()->Vec<Vec<u8>>{{['+','.join(hexvec(v['root'])for v in s)+']}')
    l.append(f'fn {k}_distributions()->Vec<Vec<u64>>{{['+','.join(a(v['counts'])for v in s)+']}')
    l.append(f'fn {k}_images()->Vec<Vec<Vec<u8>>>{{['+','.join('['+','.join(hexvec(h)for h in v['image_digests'])+']'for v in s)+']}')
(P/'oracle.blood').write_text('\n'.join(l)+'\n')
print([(k,[(r['row'],r['count'],max(r['counts']))for r in v])for k,v in result.items()if isinstance(v,list)])
