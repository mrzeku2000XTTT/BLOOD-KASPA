"""Independent original source p402 defender snapshot + actual p602 native
capture. No full state/UTXO replay; p402 bounded Python witness reconstructed
and compared to frozen prior native original state receipt."""
from pathlib import Path
import argparse,hashlib,json,runpy,subprocess,sys,re,tempfile,gzip,os
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
A=P/'archive-compact-pruning-proof-wire';M=P/'archive-smt-multipoint-stream';C=P/'archive-p602-proof-state-loopback';G=P/'archive-wire-scaled-proof-geometry';B=P/'archive-continuous-pruning-replay'
sha=lambda x:hashlib.sha256(x).hexdigest();hx=bytes.fromhex;le=lambda n:int(n).to_bytes(8,'little')
a=argparse.ArgumentParser();a.add_argument('--write',action='store_true');a.add_argument('--emit',type=Path,required=True);a.add_argument('--multi-input',type=Path);o=a.parse_args();o.emit.mkdir(exist_ok=True)
# Exact existing independent compact proof encoder; point402 gets a distinct
# fixed route93 (prior descriptor proof itself already checked).
src=(A/'generate.py').read_text().split('a,pa=one(206')[0]
g={'__file__':str(A/'generate.py')};exec(compile(src.replace('return r,result','return r,result,frames'),str(A/'generate.py'),'exec'),g)
aa=g['build'](206,657,None);dd,d,proof=g['one'](402,855,aa,93)
source=g['source'];hs=g['headers'];ids=g['ids'];index={i.hex():j for j,i in enumerate(ids)}
# Separate independent exact full-wire per-level ancestor order/math oracle.
src2=(G/'generate.py').read_text().split('\nw=json.load')[0]
k={'__file__':str(G/'generate.py')};exec(compile(src2,str(G/'generate.py'),'exec'),k)
dg=k['geometry'](402,True);cg=k['geometry'](602,True);da=k['apply'](402,dg);ca=k['apply'](602,cg)
priorgeo=json.load(open(G/'source-receipt.json'));assert k['geom_digest'](602,cg)==priorgeo['geometry'] and ca==priorgeo['application']
cmp=k['compare'](dg,cg,855,1052,402,602);assert cmp==priorgeo['comparison']
# Exact independent original accepted-past snapshot p402. Small bounded
# 402-row Python replay only to materialize state; prior full native
# 602 and 5000 receipts independently commit identical rows/root/digest.
q=runpy.run_path(str(P/'historical-transaction-replay-later/generate_vectors.py'),run_name='original_p402_snapshot')
archive=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
with gzip.open(archive,'rt')as f:cfg=json.loads(next(f));blocks=[json.loads(next(f))for _ in range(403)]
assert cfg['skip_proof_of_work'] and cfg['blockrate']['finality_depth']==200
_,states,_,stats=q['replay']('Custom450',blocks,402,0,{402},None);rows=states[402]
canon=sorted(q['rb'](x)for x in rows);state_digest=sha(le(len(canon))+b''.join(le(len(x))+x for x in canon))
# q.rb prefix 36-byte key; sort full bytes is same on unique keys.
prior=json.load(open(B/'source-receipt.json'));full=json.load(open(P/'archive-continuous-pruning-full/source-receipt.json'))
assert len(rows)==587 and prior['states']['402']==full['states']['402']==dict(count=587,root=d['point_root'],state_digest=state_digest)
def key(r):i=r['index'];return r['id']+int(i).to_bytes(max(1,(i.bit_length()+7)//8),'little')
ordered=sorted(rows,key=key);assert len({key(x)for x in ordered})==587
quote=lambda x:'"'+''.join(f'\\{v:03o}'for v in x)+'"'
def pair(r):return f'outpointAndUtxoEntryPairs {{ outpoint {{ transactionId {{ bytes: {quote(r["id"])} }} index: {r["index"]} }} utxoEntry {{ amount: {r["value"]} scriptPublicKey {{ script: {quote(r["script"])} version: {r["version"]} }} blockDaaScore: {r["daa"]} isCoinbase: {str(r["coinbase"]).lower()} }} }}'
utxo=[g['pack']('pruningPointUtxoSetChunk {'+'\n'.join(pair(r)for r in ordered)+'}'),g['pack']('donePruningPointUtxoSetChunks {}')]
def group(x):return le(len(x))+b''.join(le(len(v))+v for v in x)
upin=sha(b'KBAUTW01'+hx(d['point_id'])+hx(d['point_root'])+group(utxo))
# Use actual prior native SMT wire receives, not regenerate them here.
mc=json.load(open(M/'ACTUAL-MULTIPOINT-SMT.json'));mm=json.load(open(M/'FIXTURES.json'));m402=next(x for x in mm['cases']if x['row']==402);m602=next(x for x in mm['cases']if x['row']==602)
r402=next(x for x in mc['cases']if x['row']==402 and x['mode']=='full');assert r402['positive_review'] and r402['app_events']==3
e402=r402['events'];assert [x['field']for x in e402]==[59,60,61];smt=[hx(x['wire_hex'])for x in e402[1:]]
def pctx(folder,row,w):
    p=(folder/f'{row}-context.bin').read_bytes();assert sha(p)==w['context_pin'];return p
if o.multi_input:x402=pctx(o.multi_input,402,m402);x602=pctx(o.multi_input,602,m602)
else:
    with tempfile.TemporaryDirectory(prefix='archive-transition-smt-',dir=os.environ.get('TMPDIR')or H.parent.parent)as t:
        subprocess.run([sys.executable,str(M/'generate.py'),'--emit',t],check=True,timeout=360)
        x402=pctx(Path(t),402,m402);x602=pctx(Path(t),602,m602)
def group_at(x,p):
    n=int.from_bytes(x[p:p+8],'little');p+=8;a=[]
    for _ in range(n):
        z=int.from_bytes(x[p:p+8],'little');p+=8;a.append(x[p:p+z]);p+=z
    return a
headers=group_at(x402,272);assert len(headers)==3 and m402['shortcut_row']==da['shortcut']==203 and m402['parent_row']==da['selected']==401
snap=sha(b'KBASW001'+group(headers)+group(utxo)+group(smt))
# Exact original p602 actual full event records from frozen native process
# capture (the actor's own observed bytes, not its synthetic input oracle).
cc=json.load(open(C/'ACTUAL-P602-BUNDLE.json'));cf=json.load(open(C/'FIXTURES.json'));c=cf['pins'];pos=next(x for x in cc['cases']if x['mode']=='full')
actual=[(int(v),hx(x))for v,x in pos['actual']];assert len(actual)==263 and cc['whole_transcript']==c['whole_transcript'] and cc['snapshot']==c['new_snapshot']
assert sha(b'KBP602B1'+hx(c['point'])+hx(c['source'])+le(263)+b''.join(bytes([v])+le(len(x))+hx(sha(x))for v,x in actual))==c['whole_transcript']
assert c['root']==full['states']['602']['root'] and c['utxo_state']==full['states']['602']['state_digest']
# Prior independent 1200-header complete authority source pin, work/chain
# and sample pointers. Validate exact canonical preimages already source-bound.
raw=g['raw'];pin1200=sha(b'KBPFAU01'+le(1200)+b''.join(ids[j]+le(len(raw[j]))+raw[j]for j in range(1200)))
assert pin1200=='6433399f4bb735394818ce02a6cd92453231846e7685a72791a26cb9398abf25'
sp=[0]
for j,h in enumerate(hs[1:1200],1):
    ps=[index[x]for x in h['parentsByLevel'][0]]
    v=max(ps,key=lambda p:(int(hs[p]['blueWork'],16),ids[p]));assert v==ps[0] and v<j;sp.append(v)
def selected_ancestor(a,b):
    while b!=a and b:b=sp[b]
    return b==a
assert all(selected_ancestor(x,y)for x,y in [(402,602),(402,855),(602,1052)])
# Exact original pointers and first advances from independently verified full receipt.
changes=full['changes'];assert [(x['old'],x['point'],x['row'])for x in changes[:3]]==[(0,206,657),(206,402,855),(402,602,1052)]
assert hs[855]['pruningPoint']==ids[402].hex() and hs[1052]['pruningPoint']==ids[602].hex()
# Header-visibility-only modeled double finality from trusted original source;
# not accepted current BlockStatus. Keep in report explicitly.
def depth(s,score,point):
    if s is None:return None
    if score<200:return 0
    if score<hs[point]['blueScore']+200 or not selected_ancestor(point,s):return None
    req=score-200
    while s!=point and hs[s]['blueScore']>=req:s=sp[s]
    return s
vf=depth(855,hs[855]['blueScore']+1,402) or 402
if not selected_ancestor(402,vf):vf=402
vff=depth(sp[vf]if vf else None,hs[vf]['blueScore'],402)
last=602;assert vff is None or selected_ancestor(vff,last)
def work(j):return int(hs[j]['blueWork'],16)
def wbe(n):return int(n).to_bytes(24,'big').hex()
dp=work(855)-work(402);cp=work(1052)-work(602)
assert cmp['defender']==dp and cmp['challenger']==cp+cg[0][-1]['work']-next(x['work']for x in cg[0]if x['row']==402)
# Proof source, historical predecessor, candidate body/snapshot fit exact
# immutable lineage domain. These pins are not network authority.
def nums(x):return le(len(x))+b''.join(le(v)for v in x)
def head(point,relay,ss,typed,geometry,history,previous):
    return sha(b"KBPHDA01"+hx(pin1200)+hx(g['actual_pin'].hex())+ids[point]+ids[relay]+hx(ss)+hx(typed)+hx(geometry)+nums(history)+hx(previous))
zero=bytes(32).hex()
old=head(402,855,snap,state_digest,k['geom_digest'](402,dg),[0,206,402],zero)
new=head(602,1052,c['new_snapshot'],c['utxo_state'],c['full_geometry'],[0,206,402,602],old)
trans=sha(b"KBPTRN01"+hx(pin1200)+hx(old)+hx(new)+ids[402]+hx(wbe(cmp['defender']))+hx(wbe(cmp['challenger']))+nums([602])+le(vf)+le(1200 if vff is None else vff)+le(last))
def dfile(pp,uu,ss):return b"KBPTRD01"+group(pp)+group(uu)+group(ss)
def cfile(ev):return b"KBPTRC01"+le(len(ev))+b''.join(bytes([v])+le(len(x))+x for v,x in ev)
pre=dfile(proof,utxo,smt);cand=cfile(actual)
pins=dict(source=sha(source),authority=pin1200,defender_file=sha(pre),candidate_file=sha(cand),def_smt_context=m402['context_pin'],cand_smt_context=m602['context_pin'],
 def_point=d['point_id'],def_parent=m402['parent'],def_shortcut=m402['shortcut'],def_relay=ids[855].hex(),def_root=d['point_root'],def_sequence=d['point_sequence'],def_smt_root=m402['root'],def_smt_transcript=m402['transcript'],def_compact_descriptor=d['descriptor'],def_compact_geometry=d['geometry'],def_compact_wire=d['wire_pin'],def_full_geometry=k['geom_digest'](402,dg),def_layout=da['layout_digest'],def_utxo_wire=upin,def_state=state_digest,def_snapshot=snap,
 cand_point=c['point'],cand_relay=ids[1052].hex(),cand_root=c['root'],cand_sequence=c['sequence'],cand_smt_root=c['smt_root'],cand_state=c['utxo_state'],cand_snapshot=c['new_snapshot'],cand_compact_wire=c['compact_wire'],cand_full_geometry=c['full_geometry'],cand_layout=c['full_layout'],cand_transcript=c['whole_transcript'],defender_period=wbe(dp),challenger_period=wbe(cp),defender_total=wbe(cmp['defender']),challenger_total=wbe(cmp['challenger']),head402=old,head602=new,transition=trans)
doc=dict(scope='Exact original archive-only p402→p602 predecessor+candidate snapshot authority, independently reconstructed source and actual prior received p602 proof/UTXO/SMT, no current admission',pins=pins,
 def_geometry=dict(refs=sum(map(len,dg)),score=dg[0][-1]['score'],layout=da),compact_402=d,defender_utxo_rows=587,challenger_utxo_rows=987,comparison=cmp,header_finality=dict(cutoff=856,local_sink=855,local_point=402,vf=vf,vff=1200 if vff is None else vff,last_known=last,violation=False,header_visibility_only=True),
 original_history_old=[0,206,402],original_history_new=[0,206,402,602],next_points=[602],source_rows=1200,
 dependencies={str(z.relative_to(P)):sha(z.read_bytes())for z in [B/'source-receipt.json',B/'verification.log',P/'archive-continuous-pruning-full/source-receipt.json',G/'source-receipt.json',G/'generate.py',A/'source-receipt.json',M/'PACKAGE-SHA256.txt',M/'ACTUAL-MULTIPOINT-SMT.json',C/'PACKAGE-SHA256.txt',C/'ACTUAL-P602-BUNDLE.json',C/'VERIFICATION.json']})
def write(name,s):
    p=H/name
    if o.write:p.write_text(s)
    else:assert p.read_text()==s,name
write('FIXTURES.json',json.dumps(doc,indent=2)+'\n')
s='namespace kaspa.archive_pruning_transition\n'
for key,val in pins.items():s+='priv fn pin_'+key+'()->Vec<u8>{['+','.join(map(str,hx(val)))+']}\n'
for kk,v in [('def_full_refs',doc['def_geometry']['refs']),('def_full_score',doc['def_geometry']['score']),('def_compact_refs',d['refs']),('def_compact_unique',d['unique']),('vf',vf),('vff',doc['header_finality']['vff']),('last_known',last)]:s+=f'priv fn expect_{kk}()->u64{{{v}}}\n'
write('pins.blood',s)
for name,v in [('archive.bin',source),('def-context.bin',x402),('cand-context.bin',x602),('defender.bin',pre),('candidate.bin',cand)]:(o.emit/name).write_bytes(v)
print('exact archived transition',cmp,doc['header_finality'],trans,flush=True)
