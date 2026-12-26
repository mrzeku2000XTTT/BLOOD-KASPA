from pathlib import Path
import argparse,ast,ctypes,ctypes.util,gzip,hashlib,json,struct,runpy,sys,shutil
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;A=P/'archive-virtual-parent-selection';G=P/'archive-virtual-candidate-guard';UP=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';sha=lambda b:hashlib.sha256(b).hexdigest();le=lambda n,w=8:int(n).to_bytes(w,'little');hx=bytes.fromhex;sys.dont_write_bytecode=True
ROWS=[605,606,607,657,658,659];N=660
# exact immutable header evaluation, NOT nonce generation/search
POW=P/'pow-validation/generate.py';PROOF=P/'genesis-prefix-seq-replay/generate.py'
def oracle_functions(path,names,scope):
 t=ast.parse(path.read_text());a=[x for x in t.body if isinstance(x,ast.FunctionDef)and x.name in names];assert {x.name for x in a}==set(names);exec(compile(ast.Module(body=a,type_ignores=[]),str(path),'exec'),scope);return scope
def gen(out,prior,write=False):
 out.mkdir(parents=True,exist_ok=True);assert sha((G/'PACKAGE-SHA256.txt').read_bytes())=='5108c4db1ed01c55e0a031cc16df7d04b3737aaf922d1cc2f3fd088e87755420';prev=runpy.run_path(str(A/'fixture.py'),run_name='prior_source')['gen'](out,prior,False);assert sha(UP.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970';
 with gzip.open(UP,'rt')as z:c=json.loads(next(z));hs=[json.loads(next(z))['header']for _ in range(N)]
 assert c['skip_proof_of_work']and c['max_block_level']==254;ids=[hx(h['hash'])for h in hs];ix={i:j for j,i in enumerate(ids)}
 lib=ctypes.CDLL(ctypes.util.find_library('nettle'));permute=lib.nettle_sha3_permute;Arr=ctypes.c_uint64*25;permute.argtypes=[ctypes.POINTER(Arr)];permute.restype=None;pe=oracle_functions(POW,{'left_encode','encode_string','cshake','rol','rand','rank','matrix','heavy','pow_value','decode'},{'A':Arr,'permute':permute,'RATE':136,'MASK':(1<<64)-1,'struct':struct,'ctypes':ctypes});env=oracle_functions(PROOF,{'hbytes','proof'},{'le':le,'vec':lambda b:le(len(b))+b,'he':hx,'b2':lambda x,k:hashlib.blake2b(x,key=k,digest_size=32).digest(),'pe':pe})
 past=[];rank=lambda j:(int(hs[j]['blueWork'],16),ids[j]);texts=['KBPEH001',str(N)];powwire=b'KBPEPOW1'+le(N);levels=[];proofs=[]
 vv=lambda x:' '.join(map(str,[len(x),*x]));v2=lambda a:' '.join([str(len(a)),*[vv(x)for x in a]])
 for j,h in enumerate(hs):
  raw=env['hbytes'](h);assert hashlib.blake2b(raw,key=b'BlockHash',digest_size=32).digest()==ids[j];ls=[[ix[hx(x)]for x in l]for l in h['parentsByLevel']];ps=ls[0]if j else [];p={j};
  for k in ps:p|=past[k]
  past.append(p);sp=max(ps,key=rank)if j else N;blue=[sp]+sorted(p-past[sp]-{j},key=rank)if j else [];assert h['blueScore']==len(p)-1 and (not j or sp==ps[0]);q,passed,lv=env['proof'](h)if j else (bytes(32),False,254);assert not passed;levels.append(lv);proofs.append(q);powwire+=ids[j]+q+le(lv)
  texts.append(' '.join(map(str,[h['hash'],h['bits'],h['timestamp'],h['blueScore'],h['blueWork'].zfill(48),h['daaScore'],ix[hx(h['pruningPoint'])]if j else N,sp,vv(ps),vv(blue),q.hex(),lv,v2(ls)])))
  if j%150==0:print('evaluated exact fixed source proofs through',j,flush=True)
 # Independent complete source parent-level oracle for each genuine header
 # from measured levels and prior canonical indirect arrays, no pruning.
 allsets=[]
 for j,h in enumerate(hs):
  if not j:allsets.append([]);continue
  ls=[[ix[hx(x)]for x in l]for l in h['parentsByLevel']];ps=ls[0];sets=[ps]
  for lev in range(1,255):
   cand=set()
   for k in ps:
    if levels[k]>=lev:cand.add(k)
    elif lev<len(allsets[k]):cand.update(allsets[k][lev])
    else:cand.add(0)
   high=sorted(x for x in cand if not any(x!=y and x in past[y]for y in cand))
   if high==[0]:break
   sets.append(high)
  assert len(sets)==len(ls)and all(sorted(x)==sorted(y)for x,y in zip(sets,ls)),j;allsets.append(sets)
 cases=[]
 for row in ROWS:cases.append(dict(row=row,cutoff=604 if row<650 else 656,old=604 if row<650 else 656,point=0,mode=0))
 # Explicit diagnostic claim mutations: no canonical identity or live status.
 for mode in range(1,10):cases.append(dict(row=605,cutoff=604,old=604,point=0,mode=mode))
 # Original per-level set equality with a modeled wrong processing point656:
 # first parent in its DAG future is656, not original first655; original
 # calc_block_parents swaps and indirect set comparison permits level0 order.
 cases.append(dict(row=657,cutoff=656,old=656,point=656,mode=10));texts.append(str(len(cases)));texts.extend(' '.join(map(str,[x['row'],x['cutoff'],x['old'],x['point'],x['mode']]))for x in cases)
 txt=('\n'.join(texts)+'\n').encode();(out/'header-reference.txt').write_bytes(txt)
 r=dict(scope='Original Custom450 skip-PoW complete-source prior contexts and six actual post-elected canonical sibling checks. Fixed original nonce observation only, independent proof levels. Diagnostic mutated claims and explicit processing-point656 order control do not establish canonical identity or current.',prior_virtual=sha((A/'PACKAGE-SHA256.txt').read_bytes()),prior_guard=sha((G/'PACKAGE-SHA256.txt').read_bytes()),source_sha256=sha(UP.read_bytes()),header_pin=prev['header_sha256'],input_sha256=sha(txt),pow_oracle_sha256=sha(POW.read_bytes()),proof_source_sha256=sha(PROOF.read_bytes()),proof_wire_sha256=sha(powwire),rows=N,cases=cases,actual_rows=[dict(row=j,id=ids[j].hex(),timestamp=hs[j]['timestamp'],level=levels[j],pow=proofs[j].hex(),parents=[[ix[hx(x)]for x in l]for l in hs[j]['parentsByLevel']])for j in ROWS]);t=json.dumps(r,indent=2,sort_keys=True)+'\n';p=H/'FIXTURES.json';p.write_text(t)if write else None
 if not write:assert p.read_text()==t
 print('fixed proof roster',r['proof_wire_sha256'],'six canonical levels',[(x['row'],x['level'],len(x['parents']))for x in r['actual_rows']],flush=True);return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);p.add_argument('--prior',type=Path,required=True);p.add_argument('--write',action='store_true');a=p.parse_args();gen(a.stage,a.prior,a.write)
