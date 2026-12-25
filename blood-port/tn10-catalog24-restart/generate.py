"""Independent global/catalog oracle for the verified public capture24 producer.
No new network, bodies, wire or current authority. Preserve producer pins and
reconstruct exact existing storage objects from its already-verified source.
"""
import argparse,gzip,hashlib,json,subprocess,sys,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent;D=P/'tn10-public-capture24-adapter';S=P/'tn10-transaction-evidence'
sha=lambda b:hashlib.sha256(b).digest()
le=lambda x,w=8:int(x).to_bytes(w,'little')
hx=bytes.fromhex
zero=bytes(32)
PIN='124ab3892e7152b8487da46ff45248264e6f9f65980ececbf05f5c84c5b9ef47'
mraw=(D/'fixture-manifest.json').read_bytes();assert sha(mraw).hex()==PIN
M=json.loads(mraw)
cap=json.loads(gzip.decompress((P/'tn10-header-bundle-context/public-header-bundle.json.gz').read_bytes()))
if not (S/'public-body-source.json').exists():subprocess.run([sys.executable,str(S/'materialize.py')],check=True)
bod=json.loads((S/'public-body-source.json').read_bytes())
assert sha((S/'public-body-source.json').read_bytes()).hex()==M['body_projection_sha256']
assert sha((P/'tn10-header-bundle-context/public-header-bundle.json.gz').read_bytes()).hex()==M['header_projection_sha256']
assert cap['original_batch_sha256']==bod['original_batch_sha256']==M['original_batch_sha256']
raw=cap['rows'];body={x['row']:x for x in bod['exact_bodies']}
assert len(raw)==251 and M['target_row']==23
def header(i):
    h=raw[i]['header'];b=le(h['version'],2)+le(len(h['parents']))
    for p in h['parents']:b+=le(len(p['parentHashes']))+b''.join(hx(x)for x in p['parentHashes'])
    b+=b''.join(hx(h[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
    b+=le(h['timestamp'])+le(h['bits'],4)+le(h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
    w=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0');b+=le(len(w))+w+hx(h['pruningPoint'])
    d=hx(raw[i]['id']);assert hashlib.blake2b(b,key=b'BlockHash',digest_size=32).digest()==d
    return d,b
HH=[header(i)for i in range(251)]
def source_pin(indices):return sha(b'KBTN1001'+le(len(indices))+b''.join(HH[i][0]+le(len(HH[i][1]))+HH[i][1]for i in indices))
fullpin=source_pin(range(251));assert fullpin.hex()==bod['header_bundle_pin']
pools=[x['rows']for x in M['pools']];pins=[source_pin(x)for x in pools]
assert [p.hex()for p in pins]==[x['pin']for x in M['pools']]
order=[(x['route'],x['row'])for x in M['pairs']]
assert order==[(806,17),(807,19),(808,21),(804,9),(805,11)]
with tempfile.TemporaryDirectory(prefix='capture24-catalog-')as d:
    subprocess.run([sys.executable,str(D/'generate.py'),'--check','--emit',d],check=True)
    files={p.name:p.read_bytes()for p in Path(d).iterdir()if p.is_file()}
    for n,x in files.items():assert sha(x).hex()==M['files'][n]['sha256']
def body_bytes(i):
    t=body[i];tx=[hx(p)for p in t['preimages']]
    assert [hashlib.blake2b(x,key=b'TransactionHash',digest_size=32).hexdigest()for x in tx]==t['full_hashes']
    # Actual complete public body with original full transaction digests;
    # producer independently checked the canonical Merkle root / tx IDs.
    return tx
def obj(orig,kind,pin,row,route=0,w=b'',page=255):
    id,h=HH[orig];tx=[] if kind==1 else body_bytes(orig)
    b=b'KBCAND01'+bytes([kind])+le(row)+le(route,4)+pin+id+le(len(h),4)+le(len(tx),2)+le(len(w),4)+h+b''.join(le(len(t),4)+t for t in tx)+w
    b+=sha(b);d=sha(b)
    key=id+bytes([kind])+pin+le(route,4)
    e=id+bytes([kind])+pin+le(row)+le(route,4)+d+le(len(b),4)
    assert len(e)==113
    return key,e,d,d+e[:77]+bytes([page])
def page(i,kind):return obj(i,kind,fullpin,i,page=HH[i][0][0]>>4)
def sync(k,orig,kind,route=0,w=b''):
    return obj(orig,kind,pins[k],(2**64-1)if kind==3 else pools[k].index(orig),route,w)
def manifest(items,rev,prev):
    b=b'KBCAT001'+le(rev)+prev+bytes(153)+le(len(items),2)+b''.join(t[1]for t in sorted(items))
    return sha(b+sha(b))
def desc(items,prior=None):
    out=[]
    for j in range(16):
        s=[i for i in items if i[-1][-1]==j]
        if prior and prior[j]['count']==len(s):out.append(prior[j]);continue
        assert 0<len(s)<=64
        rev=prior[j]['revision']+1 if prior else 0;prev=hx(prior[j]['digest'])if prior else zero
        out.append(dict(revision=rev,count=len(s),digest=manifest(s,rev,prev).hex()))
    return out
p0=[page(i,1)for i in range(251)]
p1=p0+[page(23,2)]
p2=p1+[page(i,2)for _,i in order]
D0=desc(p0);D1=desc(p1,D0);D2=desc(p2,D1)
A=json.loads((P/'archive-indexed-persistent-state/oracle.json').read_text())['generations']
am=[0,1,1,2,2,2,2,3]
add=[[sync(0,i,1)for i in pools[0]],[sync(0,23,2)]]
add+=[[sync(0,i,3,r,files[f'reply{i}.wire'])]for r,i in order]
isolated={23}|{i for _,i in order}
add+=[[sync(1,i,2 if i in isolated else 1)for i in pools[1]]]
record=[];ss=[];prev=zero;catalog_prev=zero
for j,o in enumerate(M['generations']):
    ar=A[am[j]];ss+=add[j]
    assert len(ss)==o['count'] and manifest(ss,j,catalog_prev).hex()==o['catalog']
    catalog_prev=hx(o['catalog'])
    page_items=p0 if j==0 else p1 if j<7 else p2;ds=D0 if j==0 else D1 if j<7 else D2
    ix={i[2]:i[3]for i in page_items}
    for i in ss:ix.setdefault(i[2],i[3])
    index=sha(b'KBGIDX01'+le(len(ix))+b''.join(z[1]for z in sorted(ix.items())))
    marker=b'KBGLCAT1'+le(j)+prev+le(ar['revision'])+le(ar['row'])+le(ar['count'])+hx(ar['manifest'])+hx(ar['root'])
    marker+=le(j)+le(o['count'])+hx(o['generation'])+hx(o['catalog'])+hx(o['checkpoint_pin'])+b''.join(le(z['revision'])+le(z['count'],2)+hx(z['digest'])for z in ds)+le(len(ix))+index
    assert len(marker)==960;marker+=sha(marker);prev=sha(marker)
    record.append(dict(revision=j,global_digest=prev.hex(),index_digest=index.hex(),global_count=len(ix),page_count=len(page_items),pages=ds,archive_row=ar['row'],archive_digest=ar['manifest'],archive_root=ar['root'],archive_count=ar['count'],
         sync=o['generation'],catalog=o['catalog'],checkpoint_pin=o['checkpoint_pin'],source_pin=o['source_pin'],source_count=o['source_count'],current_count=o['count'],staged=o['staged'],isolated=o['isolated_bodies'],refs=o['input_refs'],high=o['high_water'],routes=o['routes'],links=o['suffix_links'],daa_deficit=o['daa_deficit'],pmt_deficit=o['pmt_deficit']))
assert record[-1]['global_count']==306 and record[-1]['current_count']==49
result=dict(scope='Separate target23 offline fixture, coherent archival plus unadmitted public current evidence; no current state authority.',producer_manifest_sha256=PIN,source_pin_full251=fullpin.hex(),target=M['target_id'],pair_order=order,generations=record)
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--source',type=Path);args=p.parse_args()
data=json.dumps(result,indent=2)+'\n'
if args.check:assert (H/'oracle.json').read_text()==data
else:(H/'oracle.json').write_text(data)
def arr(x):return '['+','.join(map(str,x))+']'
lit=lambda x:'unhex(b"'+x.hex()+'")'
def body_src(i):return f'priv fn body{i}()->Vec<Vec<u8>>{{['+','.join(lit(x)for x in body_bytes(i))+']}\n'
if args.source:
    args.source.mkdir(parents=True,exist_ok=True)
    text='namespace kaspa.tn10_catalog24_restart\npriv fn unhex(s:[u8])->Vec<u8>{let b:Vec<u8>=[];for j in 0..s.len()/2{let a=s[2*j];let c=s[2*j+1];b.push((if a>=97{a-87}else{a-48})*16+(if c>=97{c-87}else{c-48}))};move b}\n'
    for k,q in enumerate(pools):
        text+=f'priv fn pool{k}_pin()->Vec<u8>{{{lit(pins[k])}}}\npriv fn pool{k}()->Vec<kaspa.tn10_bundle.Input>{{['+','.join(f'kaspa.tn10_bundle.Input{{id:{lit(HH[i][0])},preimage:{lit(HH[i][1])}}}'for i in q)+']}\n'
    text+='priv fn all_rows()->Vec<kaspa.tn10_bundle.Input>{let v:Vec<kaspa.tn10_bundle.Input>=[]\n'
    for i,(id,b)in enumerate(HH):text+=f'v.push(kaspa.tn10_bundle.Input{{id:{lit(id)},preimage:{lit(b)}}})\n'
    text+='move v}\n'+f'priv fn full_pin()->Vec<u8>{{{lit(fullpin)}}}\n'
    for i in sorted(isolated):text+=body_src(i)
    for _,i in order:text+=f'priv fn reply{i}()->Vec<u8>{{{lit(files[f"reply{i}.wire"])}}}\n'
    for k in ('global_digest','index_digest','archive_digest','archive_root','sync','catalog','checkpoint_pin','source_pin'):
        text+='priv fn expected_'+k+'()->Vec<Vec<u8>>{['+','.join(arr(hx(x[k]))for x in record)+']}\n'
    for k in ('global_count','page_count','archive_row','archive_count','source_count','current_count','staged','isolated','refs','high','links','daa_deficit','pmt_deficit'):
        text+='priv fn expected_'+k+'()->Vec<u64>{'+arr([x[k]for x in record])+'}\n'
    text+='priv fn expected_routes()->Vec<Vec<u32>>{['+','.join(arr([z['route']for z in x['routes']])for x in record)+']}\n'
    text+='priv fn expected_route_ids()->Vec<Vec<Vec<u8>>>{['+','.join('['+','.join(arr(hx(z['id']))for z in x['routes'])+']'for x in record)+']}\n'
    text+='priv fn expected_pending()->Vec<Vec<u32>>{['+','.join(arr([z['route']for z in x['routes']if z['staged']])for x in record)+']}\n'
    (args.source/'fixture.blood').write_text(text)
print('24-coherent oracle:',[(j['revision'],j['source_count'],j['global_count'],j['global_digest'][:12])for j in record])
