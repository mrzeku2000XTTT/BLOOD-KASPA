"""Independent 64-shard copy-on-write byte oracle, actual public indexed state."""
import hashlib,json,zlib,struct,re
from pathlib import Path
P=Path(__file__).resolve().parent;B=P.parent
sha=lambda a:hashlib.sha256(a).digest()
le=lambda a,n:a.to_bytes(n,'little')
arc=(B.parent/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz').read_bytes()
assert sha(arc).hex()=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
data=json.loads((B/'historical-indexed-state-replay/source-receipt.json').read_text())
assert data['archive_sha256']==sha(arc).hex()
native=(B/'historical-indexed-state-replay/native-full-tests.blood.native').read_text()+(B/'historical-indexed-state-replay/public_diagnostic_tests.blood').read_text()
def hi(h):
    p=10
    for i in range(int.from_bytes(h[2:10],'little')):
        n=int.from_bytes(h[p:p+8],'little');p+=8+32*n
    return hashlib.blake2b(h,digest_size=32,key=b'BlockHash').digest(),h[p+32:p+64],h[p+64:p+96]
def rows(row):
    r=data['actual_children'][str(row)]
    raw=bytes.fromhex(re.search(r'fn archived_'+str(row)+r'\(\).*?header:hex_bytes\("([0-9a-f]+)"\)',native).group(1))
    ident,seq,root=hi(raw);assert ident.hex()==r['header'] and root.hex()==r['root']
    groups=[{} for _ in range(64)]
    for a in r['rows']:
        tx=bytes.fromhex(a['id']);idx=a['index'];k=b'\x1b'+tx+le(idx,max(1,(idx.bit_length()+7)//8))
        s=bytes.fromhex(a['script']);v=struct.pack('<QHQ',a['value'],a['version'],len(s))+s+struct.pack('<QB',a['daa'],a['coinbase'])+b'\0'
        assert k not in groups[tx[0]>>2];groups[tx[0]>>2][k]=v
    return ident,root,seq,groups
def crc(x):return le(zlib.crc32(x)&0xffffffff,4)
def seal(x):return x+crc(x)
def emit(d):return b''.join(le(len(k),2)+le(len(v),4)+k+v for k,v in sorted(d.items()))
def image(d,rev):return seal(b'KBP10DB!'+b'\1'+le(rev,8)+le(len(d),4)+emit(d))
def wal(a,b,old,new,rev):
    header=seal(b'KBPWAL01'+le(rev-1 if rev else 0,8)+crc(a[:-4]))
    if rev==0:return header
    rem={k:v for k,v in old.items()if new.get(k)!=v};add={k:v for k,v in new.items()if old.get(k)!=v}
    body=le(rev-1,8)+le(rev,8)+crc(a[:-4])+crc(b[:-4])+le(len(rem),2)+le(len(add),2)+le(len(b),4)+emit(rem)+emit(add)+b
    frame=seal(seal(b'FRM1'+le(len(body),4))+body)
    return header+bytes(y for x in frame for y in (0xa0|(x>>4),0xa0|(x&15)))
def sequence(tips):
    prev=b'\0'*32;old=None;out=[];locals=[0]*64;descriptors=[None]*64
    for rev,row in enumerate(tips):
        ident,root,seq,groups=rows(row);images=[];changed=[];sizes=[];counts=[]
        for i,g in enumerate(groups):
            prevg=g if old is None else old[i]
            if old is not None and prevg==g:
                images.append(sha(image(g,locals[i])).hex());continue
            before=image(prevg,locals[i])
            if old is not None:locals[i]+=1
            after=image(g,locals[i]);log=wal(before,after,prevg,g,locals[i]);obj=b'KBBREDO1'+le(len(before),4)+le(len(log),4)+before+log
            descriptors[i]=le(locals[i],8)+le(len(g),2)+sha(obj)+le(len(obj),4)
            changed.append(i);sizes.append(len(obj));images.append(sha(after).hex())
        n=sum(map(len,groups))
        m=b'KBBIDX64'+le(rev,8)+le(row,8)+ident+root+seq+le(n,8)+prev+b''.join(descriptors)
        m+=sha(m);assert len(m)==3136;prev=sha(m);old=groups
        out.append(dict(row=row,revision=rev,id=ident.hex(),root=root.hex(),sequence=seq.hex(),count=n,counts=list(map(len,groups)),local_revisions=locals.copy(),manifest=prev.hex(),image_digests=images,changed=changed,object_bytes=sum(sizes),staging_bytes=sum(sizes)+len(m),max_object=max(sizes)))
    return out
result={'archive_sha256':sha(arc).hex(),'generations':sequence([4996,5000,4996,5000])}
(P/'oracle.json').write_text(json.dumps(result,indent=2)+'\n')
a=lambda v:'['+','.join(map(str,v))+']'
hx=lambda h:a(bytes.fromhex(h))
s=result['generations'];ls=['namespace kaspa.archive_indexed_disk']
for field in ('count','staging_bytes'):
    ls.append(f'fn expected_{field}()->Vec<u64>{{{a([v[field] for v in s])}}}')
for field in ('manifest','root'):
    ls.append(f'fn expected_{field}()->Vec<Vec<u8>>{{['+','.join(hx(v[field]) for v in s)+']}')
for field in ('changed','counts','local_revisions'):
    ls.append(f'fn expected_{field}()->Vec<Vec<u64>>{{['+','.join(a(v[field])for v in s)+']}')
ls.append('fn expected_images()->Vec<Vec<Vec<u8>>>{['+','.join('['+','.join(hx(d)for d in v['image_digests'])+']'for v in s)+']}')
(P/'oracle.blood').write_text('\n'.join(ls)+'\n')
for v in s:print(v['row'],v['count'],len(v['changed']),v['staging_bytes'],v['manifest'][:16])
