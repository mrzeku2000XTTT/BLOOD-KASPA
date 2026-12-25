#!/usr/bin/env python3
"""Actual non-genesis high-level captured slices, pinned Rust parity offline."""
import argparse,gzip,hashlib,json,os,runpy,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
PINS={
 'pruning-proof-level-validation/derive.blood':'d1b9a190056825aa6ad6d2e26adfaa6feb5b4ac5c4dd4dd8b4cc66ca2c7704b1',
 'pruning-proof-level-validation/structure.blood':'7626f8b1cd61d1cf66ed000bd53f510eb7595b109d4eec2fb35c51048c5bc9ba',
 'pruning-proof-level-validation/header.blood':'da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5',
 'pruning-proof-level-validation/pow.blood':'ff96f5828e13cad3cb30b1cea2885b77dd4cfdee5545bdb64e713637539a4ed1',
 'pruning-proof-level-validation/target.blood':'ce91d6971e207b63b5f5c91feda9f7270a96c8748bbd291ebbdc5a66b0c0205d',
 'pruning-proof-level-validation/work.blood':'5c418d94e7578945f7abe131e58c5fae0db32b6834169774c5f460a176998f29',
 'pruning-proof-level-validation/coloring.blood':'915fceeabe27098dcc8c410c78bc40e552b940fccecb66761dd791a9da5d6d35',
 'core-workspace/header/parse.blood':'d131aaf467e494075aa28356a3ebc5aaaa7b4f38eaf502a023cce27256a2a424',
 'core-workspace/header/hash.blood':'9399adeca8f020d7f8c117e494e36a5cb1ad19fc316ddd022a94ff4e04aff059',
 'dag-state-replay/state.blood':'33e2c47ee0d253c18685b492e6b25acaea64f1dd3e8eb433ef38ea2aa957c8c1',
 'dag-reachability-lab/reachability.blood':'d64650a744b350ea69c36231c3d1b6ab0ff0da067c0c390677bd4340ae286ad4',
 'next-reachability-integration/bridge.blood':'bbdcf61568e8c1d632981cf3886a6f734408baf7f6434d9d43d26435f121f013',
 'next-reachability-integration/ancestry.blood':'fa25ae76ce29234d864dc2f19894a6a984d61770ce04ff154536f67cd5a868a6',
 'next-reachability-integration/verify.py':'74c8ae025913a0db8148f319a06162182c44fb085cc573f84bbde68c3bc8b7ac',
 'dag-reachability-lab/verify.py':'37bc19dc3f59b41951b4e25552c69fde283c1fb29ad324b95ce01c1407761d85',
 'dag-reachability-lab/oracle.template.rs':'c630882ac1fc19711a1124ae2182f6481da4da17932f2faac7f36a5a27521773',
 'next-tn10-dag-context-integration/verify.py':'b0e640391e6e512d9a5a221bda1ded76b41b3e6046adbbf2479b977a3bd32399',
 'tn10-header-bundle-context/pow_oracle.py':'ba566de5a1d55509d82898719fde88c6013cce6e27365e98e12d1b254a091aa7',
 'tn10-header-bundle-context/public-header-bundle.json.gz':'6b31af1832280d1e4c849e82da480234a4e8ad06e4b4563e7de1e95b3ea598ac',
 'tn10-header-bundle-context/source-receipt.json':'f05fe16a039f20568d129dd8cc7f7f94f45c9aac307035035200a92893bdec1e',
}
def pinned(p,sha):b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==sha,p;return b
def read(n):return pinned(P/n,PINS[n])
def le(v,n=8):return int(v).to_bytes(n,'little')
def src_slice(txt,start,end):return txt[txt.index(start):txt.index(end,txt.index(start))]
def rust_src(root):
 d=pinned(root/'consensus/src/processes/difficulty.rs','06119bc7d5e818f7be3ab207f4df5f5407e7e879e0e62af2dbcbd6a166a80c0d').decode()
 p=pinned(root/'consensus/pow/src/lib.rs','5bd2384bf40b6fe087d66c7227179450a02d928cf480b5a4338c7fde79bb10bb').decode()
 m=pinned(root/'consensus/src/processes/pruning_proof/mod.rs','ae927a8e3b80238b6de406cea26ef2965e18b6010518d6c7edbe64670e3993c3').decode()
 l=pinned(root/'consensus/core/src/lib.rs','67dc7765b5373bda934b696165b5f2cae061711fa4e8fb1af22d3901eed8eb99').decode()
 assert 'pub const MAX_WORK_LEVEL: BlockLevel = 128;' in l
 body=src_slice(m,'    fn block_at_depth(', '\n}\n\nimpl<T: GhostdagStoreReader>')
 level=p[p.index('pub fn calc_level_from_pow('):];assert level.strip().endswith('}')
 # Isolate exact function end; source pin makes delimiter deterministic.
 level=level[:level.index('\n}')+2]
 return (H/'oracle.template.rs').read_text().replace('/*WORK*/',src_slice(d,'pub fn level_work(', '#[derive(Eq)]')).replace('/*LEVEL*/',level).replace('/*DEPTH*/',body)
def header_preimage(h,zero=False):
 out=le(h['version'],2)+le(len(h['parents']))
 for l in h['parents']:out+=le(len(l['parentHashes']))+b''.join(bytes.fromhex(p)for p in l['parentHashes'])
 out+=b''.join(bytes.fromhex(h[k]) for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))
 out+=le(0 if zero else h['timestamp'])+le(h['bits'],4)+le(0 if zero else h['nonce'])+le(h['daaScore'])+le(h['blueScore'])
 w=int(h['blueWork'],16).to_bytes(24,'big').lstrip(b'\0')
 return out+le(len(w))+w+bytes.fromhex(h['pruningPoint'])
def fixtures(numbers,oracle):
 data=json.loads(gzip.decompress(read('tn10-header-bundle-context/public-header-bundle.json.gz')))['rows']
 proof=json.loads(read('tn10-header-bundle-context/source-receipt.json'))['fixtures']['actual_full']['proofs']
 rows=[]
 for n in numbers:
  r=data[n];h=r['header'];raw=header_preimage(h);pre=hashlib.blake2b(header_preimage(h,True),key=b'BlockHash',digest_size=32).digest()
  assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).hexdigest()==r['id']
  digest,_=oracle['pow_value'](pre,int(h['timestamp']),int(h['nonce']));value=int.from_bytes(digest,'little')
  bits=h['bits'];target=(bits&0x7fffff)<<(8*((bits>>24)-3));assert 0<value<=target
  assert digest.hex()==proof[n]['pow'] and proof[n]['level']==max(0,250-value.bit_length())
  rows.append(dict(n=n,id=r['id'],header=h,raw=raw,pow=digest,actual=proof[n]['level'],own=(1<<256)//(target+1)))
 return rows
def derive(rows,level):
 inds=[i for i,r in enumerate(rows) if r['actual']>=level]
 ids={rows[i]['id']:j for j,i in enumerate(inds)}
 parents=[]
 for j,i in enumerate(inds):
  h=rows[i]['header'];raw=h['parents'][level]['parentHashes'];ps=[ids[p]for p in raw if p in ids]
  assert all(p<j for p in ps) and bool(ps)==bool(j)
  assert all(int(rows[inds[p]]['header']['blueWork'],16)<int(h['blueWork'],16)for p in ps)
  parents.append(ps)
 past=[{0}];selected=[65535];scores=[0];work=[0];blue=[[]]
 floor=1<<(level+6)
 own=[max(rows[i]['own'],floor)for i in inds]
 for j,ps in enumerate(parents[1:],1):
  union={j}.union(*(past[p]for p in ps))
  assert all(a not in past[b] and b not in past[a] for ai,a in enumerate(ps)for b in ps[ai+1:])
  key=lambda p:(work[p],bytes.fromhex(rows[inds[p]]['id']))
  sp=max(ps,key=key);members=[sp]+sorted(union-past[sp]-{j},key=key)
  past.append(union);selected.append(sp);scores.append(scores[sp]+len(members));work.append(work[sp]+sum(own[m]for m in members));blue.append(members)
 assert len(inds)<124 and max(range(len(inds)),key=lambda p:(work[p],bytes.fromhex(rows[inds[p]]['id'])))==len(inds)-1
 return dict(level=level,inds=inds,parents=parents,selected=selected,scores=scores,work=work,blue=blue,past=past,floor=floor)
def b(x):return '['+','.join(map(str,x))+']'
def vector(rows,levels,depths):
 out=['namespace kaspa.pruningproofstructure','fn hx(s:[u8])->Vec<u8>{let v:Vec<u8>=[];for j in 0..s.len()/2{let a=s[2*j];let b=s[2*j+1];v.push(((if a<=57{a-48}else{a-87})<<4)|(if b<=57{b-48}else{b-87}))};v}',
 'test "genuine non-genesis proof levels actual PoW and bounded reachability depth" {','let hs:Vec<ClaimedHeader>=[]']
 for i,r in enumerate(rows):
  out.append(f'let .Some(h{i})=kaspa.header.parse_preimage(hx(b"{r["raw"].hex()}")) else{{assert false;return}}')
  out.append(f'hs.push(ClaimedHeader{{header:move h{i},claimed_hash:hx(b"{r["id"]}")}})')
 out.append('let .Ok(c)=open_slice(hs) else{assert false;return}')
 for i,r in enumerate(rows):
  out.append(f'assert slice_measured_level(c,{i})==.Some({r["actual"]})')
  out.append(f'assert slice_pow(c,{i})==.Some(hx(b"{r["pow"].hex()}"))')
 views='['+', '.join(f'SliceInput{{level:{l["level"]},rows:{b(l["inds"])}}}'for l in levels)+']'
 out+=[f'let .Ok(result)=review_slice(c,{views},{len(rows)-1}) else{{assert false;return}}','assert result.required_levels==251 && !result.full_proof_authorized && !result.current_import_allowed']
 for j,l in enumerate(levels):
  pre=f'result.levels[{j}]';inds=l['inds']
  out += [f'assert {pre}.level=={l["level"]}',f'assert {pre}.depth_m_anchor=={inds[depths[j][-1]]}',f'assert {pre}.structural is .Some(.InsufficientScore)']
  for row,i in enumerate(inds):
   x=f'{pre}.derived.rows[{row}]'
   sp=l['selected'][row]
   out += [f'assert {x}.header=={i} && {x}.selected_parent=={65535 if sp==65535 else inds[sp]} && {x}.blue_score=={l["scores"][row]}',
           f'assert {x}.blue_work_be=={b(l["work"][row].to_bytes(24,"big"))} && {x}.blues=={b([inds[k] for k in l["blue"][row]])} && {x}.reds.len()==0']
  for q,d in enumerate((0,1,2,1000)):
   out.append(f'assert observed_slice_depth({pre},{d})==.Some({inds[depths[j][q]]})')
  for a,x in enumerate(inds):
   for bi,y in enumerate(inds):
    answer='true' if a in l['past'][bi] else 'false'
    out.append(f'assert observed_slice_relation(c,{pre},{x},{y})==.Some({answer})')
  omitted=set(range(len(rows)))-set(inds)
  if omitted:out.append(f'assert observed_slice_relation(c,{pre},{min(omitted)},{inds[-1]}).is_none()')
 # Real bytes included in incorrect requested level: exact proof level refusal.
 out.append(f'assert review_slice(c,[SliceInput{{level:22,rows:{b(levels[0]["inds"])}}}],{len(rows)-1}) is .Err(.Derivation(.Shape(.WrongBlockLevel)))')
 if len(levels)>1:
  # Guaranteed wrong adjacent anchor: upper root row7 omitted by lower cropped view.
  upper=levels[0];lower=levels[1];omit=upper['inds'][depths[0][-1]]
  crop=lower['inds'][lower['inds'].index(omit)+1:]
  assert crop
  out.append(f'assert review_slice(c,[SliceInput{{level:{upper["level"]},rows:{b(upper["inds"])}}},SliceInput{{level:{lower["level"]},rows:{b(crop)}}}],{len(rows)-1}) is .Err(.MissingCrossAnchor)')
 out.append('}')
 return '\n'.join(out)+'\n'

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--rust-root',required=True,type=Path);ap.add_argument('--rustc',default='rustc');ap.add_argument('--blood',default='blood');a=ap.parse_args()
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',PYTHONDONTWRITEBYTECODE='1')
 def run(cmd,**kw):return subprocess.run(cmd,env=env,check=True,**kw)
 for n in PINS:read(n)
 poworacle=runpy.run_path(str(P/'tn10-header-bundle-context/pow_oracle.py'))
 reach=runpy.run_path(str(P/'dag-reachability-lab/verify.py'))
 independent=runpy.run_path(str(P/'next-reachability-integration/verify.py'))
 parentoracle=runpy.run_path(str(P/'next-tn10-dag-context-integration/verify.py'))
 with tempfile.TemporaryDirectory(prefix='tn10-proof-levels-') as t:
  t=Path(t);run([a.rustc,'--version'])
  def build(name,code):
   p=t/(name+'.rs');p.write_text(code);run([a.rustc,'--edition=2024','-A','warnings',p,'-o',t/name]);return t/name
  depth=build('levels',rust_src(a.rust_root))
  ro=build('reach',reach['rust_harness'](*(reach['source'](a.rust_root,n)for n in ('interval.rs','inquirer.rs'))))
  po=build('parent',parentoracle['rust_code'](a.rust_root))
  for engine,numbers,level_ids in [('native',[3,7,40,61,63,70,119,131,148,154,162],[21,20,19]),('vm',[7,162],[21])]:
   rows=fixtures(numbers,poworacle);levels=[derive(rows,l) for l in level_ids]
   q=['P '+r['pow'].hex() for r in rows]+['W '+str(l['level'])for l in levels]
   expected=[r['actual']for r in rows]+[l['floor']for l in levels]
   dtests=[];dtruth=[];rq=[];rt=[];pq=[];pt=[]
   for l in levels:
    inds=l['inds'];ps=l['parents'];sel=l['selected'];n=len(inds)
    # Independent graph closure and selected tree span/cover reference.
    spans,covers,truth=independent['local_oracle'](ps,[65535]+sel[1:])
    assert truth==[int(a in l['past'][b])for a in range(n)for b in range(n)]
    rq.extend(' '.join(str(x)for s in [spans[a],spans[b],*[spans[i]for i in covers[a]]]for x in s)for a in range(n)for b in range(n));rt.extend(truth)
    for i in range(1,n):
     pq.append(' '.join(rows[inds[p]]['id']+l['work'][p].to_bytes(24,'big').hex()for p in ps[i]))
     pt.append(rows[inds[sel[i]]]['id'])
    ds=[]
    for delta in (0,1,2,1000):
     line='D '+str(delta)+' '+' '.join(f'{score} {s}'for score,s in zip(l['scores'],sel))
     q.append(line)
     at=n-1
     while l['scores'][-1]-l['scores'][at]<=delta and sel[at]!=65535:at=sel[at]
     expected.append(at);ds.append(at)
    dtests.append(ds)
   vals=list(map(int,run([depth],input='\n'.join(q)+'\n',text=True,capture_output=True).stdout.split()))
   assert vals==expected
   rel=list(map(int,run([ro],input='\n'.join(rq)+'\n',text=True,capture_output=True).stdout.split()))
   assert rel==rt
   choices=run([po],input='\n'.join(pq)+'\n',text=True,capture_output=True).stdout.splitlines()
   assert [s.split()[0]for s in choices]==pt
   print(engine,'actual source indices',numbers,'levels',level_ids,'occurrences',sum(len(l['inds']) for l in levels),'compiled depth/work/level',len(q),'selected-parent',len(pq),'reachability',len(rq),flush=True)
   for l,ds in zip(levels,dtests):print(' actual level',l['level'],'rows',len(l['inds']),'tip score',l['scores'][-1],'depth-M source row',rows[l['inds'][ds[-1]]]['n'],'work',l['work'][-1],flush=True)
   pkg=t/engine;pkg.mkdir()
   for f in H.glob('*.blood'):shutil.copyfile(f,pkg/f.name)
   for n in PINS:
    if n.endswith('.blood'):(pkg/Path(n).name).write_bytes(read(n))
   (pkg/'parity_tests.blood').write_text(vector(rows,levels,dtests))
   for cmd in (['check'],['lint'],['test','--engine',engine,'--timeout','180']):
    run([a.blood,'--db',t/(engine+'-db'),*cmd],cwd=pkg)
   shutil.rmtree(pkg);shutil.rmtree(t/(engine+'-db'))
if __name__=='__main__':main()
