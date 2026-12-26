#!/usr/bin/env python3
from pathlib import Path
import runpy,json,hashlib,argparse,sys,collections,gzip,base64
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
Q=P/'trusted-cover-rust-reference-differential';prior=runpy.run_path(str(Q/'run_reference.py'),run_name='prior_numeric')
MAX=(1<<64)-1
def compare(o):
 a=(P/'pruning-apply-rust-reference-differential/VERIFICATION.json').read_bytes();assert sha(a)=='f610cbbce6c7d9f973aa68c4f3128ca95a13e2a2f97a18262587b02d6e27cc16';ap=json.loads(a);assert sha((o/'apply.bin').read_bytes())==ap['output_sha256']
 hs,_,_=prior['load']();hi,exp,*_=prior['prior']['load_inputs']();assert hs==hi[:1053]
 b=(P/'archive-retained-ghostdag-context/source-receipt.json').read_bytes();assert sha(b)=='23127fcdbdd3f764592d3ae72e4386e831045181131630cc649e897da736f4d2';prev=json.loads(b)
 cap=(P/'archive-ibd-witness-loopback/ACTUAL-ARCHIVE-IBD.json').read_bytes();assert sha(cap)=='3e5280881371b4432bbdd643cdaaf43d94f470595d72fb7dc644120ae1749502';ix={h['hash']:j for j,h in enumerate(hs)}
 def ancestors(root):
  seen=set();q=[root]
  while q:
   j=q.pop()
   if j in seen:continue
   seen.add(j)
   if j:q.extend(ix[x]for x in hs[j]['parentsByLevel'][0])
  return seen
 result=[]
 for point,relay,high,count in [(206,657,320,109),(602,1052,720,117)]:
  f=o/f'post{point}.bin';raw=f.read_bytes();assert raw[:8]==b'KBPOST01';p=8
  def take(n):
   nonlocal p;assert p+n<=len(raw);z=raw[p:p+n];p+=n;return z
  def u():return int.from_bytes(take(8),'little')
  def v():return [u()for _ in range(u())]
  z=[u()for _ in range(6)];assert z[:2]==[point,relay]
  rows=[]
  order=json.loads(cap)['header_body_order']if point==206 else sorted(ancestors(high)-ancestors(point));assert len(order)==z[2] and set(order)==ancestors(high)-ancestors(point)
  for _ in range(count):
   j,strict,cold,size,sp=[u()for _ in range(5)];blue=v();red=v();sizes=[(u(),u())for _ in range(u())];score=u();work=take(24).hex();daa,bits=u(),u();dw=v();pm=u();pw=v();levels=[v()for _ in range(u())];fpm=u();fpw=v();sample,pp,mr,fp=[u()for _ in range(4)]
   h=hs[j];q=exp[j];assert (sp,score,int(work,16),daa,bits,fpm,fpw,dw)==(ix[h['parentsByLevel'][0][0]],h['blueScore'],int(h['blueWork'],16),h['daaScore'],h['bits'],q['pmt'],q['pmt_samples'],q['daa_samples']);assert pp==ix[h['pruningPoint']] and mr==fp==MAX
   assert levels==[sorted(ix[x]for x in ps)for ps in h['parentsByLevel']];assert cold==1 and pm==MAX and not pw and size<27
   if point==206:
    old=prev['baseline']['results'][len(rows)];rest=prev['supplement']['results'][len(rows)]
    assert (j,sp,blue,red,dict(sizes),score,dw,daa,bits,size,fpm,fpw)==(old['row'],old['sp'],old['blue'],old['red'],{int(k):v for k,v in old['sizes'].items()},old['score'],old['daa'],old['derived_daa'],old['derived_bits'],len(old['pmt']),rest['derived_pmt'],rest['pmt'])
   rows.append(dict(row=j,strict=strict,cold=cold,cold_pmt_size=size,selected=sp,blues=blue,reds=red,sizes=sizes,score=score,work=work,daa=daa,bits=bits,difficulty=dw,levels=levels,full_pmt=fpm,full_pmt_samples=fpw,pruning_sample=sample,declared_point=pp))
  tail=[u()for _ in range(6)];assert tail==[len(order)-count,count,0,0,count,count];stop=p;assert take(6)==b'\x01'*6 and p==len(raw)
  sr=collections.Counter(q['strict']for q in rows);assert sr=={1:2,2:count-5,3:3};assert rows[0]['cold_pmt_size']==7
  result.append(dict(point=point,relay=relay,high=high,received=z[2],trusted=z[3],proof_only_without_status=z[4],complete_reference_seed=z[5],order=order,new=count,overlap=tail[0],strict_valid=0,conditional_valid=0,full_reference_valid=count,strict_pmt=sr[1],strict_missing=sr[2],strict_invalid=sr[3],first=rows[0]['row'],first_pmt_size=7,digest=sha(raw[:stop]),output_sha256=sha(raw),controls=6,structural_digest=ap['cases'][0 if point==206 else 1]['digest'],rows=rows))
 return dict(scope='Actual selected original Rust methods after actual compact proof application; semantic header/status/cache/depth adapters, archive skip-PoW. p206 original observed IBD roster; p602 original independently derived witness only. Strict no ordinary acceptance; complete original ancestor supplement diagnostic; no actual status authority, body/UTXO execution or current admission.',prior_blood_p206_receipt=sha(b),current_admission=False,actual_state_write=False,cases=result)
def blood(r):
 lines=['namespace kaspa.scalable_proof','test "actual original post pruning header contexts and strict status refusal" {',' provide {std.sys.Host}{','  let .Ok(raw)=try std.sys.Fs.read_regular_bounded_nofollow("archive-source.bin",MAX_SOURCE) else{assert false;return}','  let pin=unhex(b"27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2")','  let .Ok(s)=open_archive(raw.view_of(),pin) else{assert false;return}']
 for a in r['cases']:
  q=a['point'];relay=a['relay'];high=a['high'];z='p'+str(q);order=str(a['order']).replace(', ','u64,')[:-1]+'u64]'
  if q==602:lines.append('  let .Ok(a402)=build_archive_descriptor(s,402,855,.Some(a206.clone())) else{assert false;return}')
  prev='.None' if q==206 else '.Some(a402.clone())'
  lines += [f'  let .Ok(a{q})=build_archive_descriptor(s,{q},{relay},{prev}) else{{assert false;return}}',f'  let .Ok(c{q})=derive_archive_cover(raw.view_of(),pin,{q},{relay}) else{{assert false;return}}',f'  let ord{q}:Vec<u64>={order}',f'  let .Ok({z})=review_archive_post_headers(raw.view_of(),pin,a{q},c{q},{high},ord{q}) else{{assert false;return}}',f'  let r{q}=post_apply_report({z})',f'  assert r{q}.digest==unhex(b"{a["digest"]}")',f'  assert r{q}.structural_digest==unhex(b"{a["structural_digest"]}")']
  for field,x in [('point',q),('frontier',relay),('high',high),('received',a['received']),('overlap',a['overlap']),('trusted_status_model',a['trusted']),('proof_only_without_status',a['proof_only_without_status']),('complete_reference_seed',a['complete_reference_seed']),('new_rows',a['new']),('strict_valid',0),('conditional_valid',0),('full_reference_valid',a['new']),('first_cold_blocked',a['first']),('first_cold_pmt_samples',7),('strict_pmt_failures',a['strict_pmt']),('strict_missing_parents',a['strict_missing']),('strict_invalid_parents',a['strict_invalid']),('missing_pruning_samples',a['new'])]:
   lines.append(f'  assert r{q}.{field}=={x}')
  lines += [f'  assert !r{q}.status_authenticated&&!r{q}.current_admission',f'  assert post_current_admission({z}) is .Err(.Authority)']
 lines+=['  let short=ord206.clone();let _=short.pop()?','  assert review_archive_post_headers(raw.view_of(),pin,a206,c206,320,short) is .Err(.Range)','  let wrong=ord602.clone();let z=wrong[0];wrong[0]=wrong[2];wrong[2]=z','  assert review_archive_post_headers(raw.view_of(),pin,a602,c602,720,wrong) is .Err(.Parent)',' }','}']
 return '\n'.join(lines)+'\n'
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--rust-stage',required=True,type=Path);p.add_argument('--check',action='store_true');x=p.parse_args();r=compare(x.rust_stage);s=blood(r)
 if x.check:assert (H/'native_tests.blood').read_text()==s
 else:(H/'native_tests.blood').write_text(s)
 raw=(json.dumps(r,indent=2,sort_keys=True)+'\n').encode()
 if x.check:assert gzip.decompress(base64.b64decode((H/'COMPARISON.json.gz.b64').read_bytes()))==raw
 else:(H/'COMPARISON.json.gz.b64').write_bytes(base64.encodebytes(gzip.compress(raw,mtime=0)))
 (x.rust_stage/'comparison.json').write_bytes(raw)
 for a in r['cases']:print({k:v for k,v in a.items()if k not in ('rows','order')})
