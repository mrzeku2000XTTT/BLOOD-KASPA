#!/usr/bin/env python3
"""Compile original selected pruning/HST/antipast/IBD methods in a local
source-only adapter. No process network or real status/DB writes."""
from pathlib import Path
import argparse,gzip,hashlib,json,os,runpy,subprocess,sys
H=Path(__file__).resolve().parent;P=H.parent;R=P.parent;sys.dont_write_bytecode=True
C=P/'contextual-rust-reference-differential';B=P/'archive-staged-header-commit-diagnostic';A=P/'archive-official-order-ibd-preparation';sha=lambda b:hashlib.sha256(b).hexdigest()
PRE={'reference.rs':'e11bf8925672e814090f1bf3b3ad5bc30aa9e445f55976ddf686041c1bc55621','stage_reference.py':'bd22711394cb010dd21278a58761ec7f24e31410d8bcd66d8e23d739fb63f799'}
for f,p in PRE.items():assert sha((C/f).read_bytes())==p
prior=runpy.run_path(str(C/'stage_reference.py'),run_name='previous_original_methods');extract=prior['extract']
UP={}
for row in (B/'SOURCE-SHA256.txt').read_text().splitlines():
 h,p=row.split('  ')
 if p in ('consensus/src/pipeline/header_processor/processor.rs','consensus/src/processes/pruning_proof/apply.rs','consensus/src/consensus/mod.rs','consensus/src/processes/pruning.rs','protocol/flows/src/ibd/flow.rs'):UP[p]=h
# Frozen exact traversal sources pinned independently of behavioral output.
UP.update({'consensus/src/processes/traversal_manager.rs':'f7aa688f5e1dfe13200656849754dfbf05dd4c5fe5502b9f78acf84fe61f21ae','protocol/flows/src/v10/request_antipast.rs':'bf1e336d1079d5c59f8f346b832c833fdd1cb96f60a028f90916adf242dbf725','consensus/core/src/errors/pruning.rs':'142f44c8a6c9db05ee78da7b0d93e3a09a23b8c40b41e824baca2bff235a3894'})
# Exact archived cutoff/sink/proof combinations. Partial original case is a
# low-level original predicate control; Blood intentionally refuses the
# incomplete range before reaching the stage boundary.
CASES=[
 (655,0,655,0,206,[0,206],2),
 (657,0,657,0,206,[0,206],0),
 (657,0,657,206,206,[0,206],4),
 (657,0,657,0,206,[0],3),
 (657,0,657,0,205,[0,206],5),
 (657,0,657,0,206,[206,0],3),
 (657,0,657,0,206,[0,205,206],3),
 (655,1,655,0,206,[0,206],1),
 (655,0,655,206,205,[0],2), # sink error precedes history/timestamp/proof
 (657,0,657,206,205,[0],3), # history error precedes timestamp/proof
 (657,0,657,206,205,[0,206],4), # timestamp precedes proof mismatch
]
MAX=(1<<64)-1
TIMES=[(10,600010,True),(10,600009,False),(10,9,False),(0,600000,True),(0,599999,False),(MAX-600000,MAX,True),(MAX-1,MAX,False),(MAX,0,False)]
def fixture(out):
 p=R/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz';assert sha(p.read_bytes())=='b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970'
 with gzip.open(p,'rt')as f: cfg=json.loads(next(f));h=[json.loads(next(f))['header']for _ in range(658)]
 assert cfg['skip_proof_of_work'] and (cfg['blockrate']['pruning_depth'],cfg['blockrate']['finality_depth'],cfg['blockrate']['mergeset_size_limit'])==(450,200,64)
 le=lambda x,n=8:int(x).to_bytes(n,'little');rows=lambda v:' '.join(map(str,[len(v),*v]));keys=[bytes.fromhex(r['hash'])for r in h];ix={k:j for j,k in enumerate(keys)};assert len(ix)==len(h)
 work=[int(x['blueWork'],16)for x in h];score=[x['blueScore']for x in h];rank=lambda j:(work[j],keys[j]);past=[];orig=[]
 for j,g in enumerate(h):
  lev=g['parentsByLevel'];raw_work=bytes.fromhex(g['blueWork']).lstrip(b'\0');pre=le(g['version'],2)+le(len(lev))+b''.join(le(len(v))+b''.join(bytes.fromhex(x)for x in v)for v in lev)+b''.join(bytes.fromhex(g[k])for k in ('hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment'))+le(g['timestamp'])+le(g['bits'],4)+le(g['nonce'])+le(g['daaScore'])+le(g['blueScore'])+le(len(raw_work))+raw_work+bytes.fromhex(g['pruningPoint']);assert hashlib.blake2b(pre,key=b'BlockHash',digest_size=32).digest()==keys[j]
  ps=[ix[bytes.fromhex(x)]for x in lev[0]]if lev else [];assert all(q<j for q in ps);p={j};
  for q in ps:p|=past[q]
  past.append(p);sp=max(ps,key=rank)if ps else len(h);blue=[sp]+sorted(p-{j}-past[sp],key=rank)if ps else [];assert not ps or sp==ps[0]
  def ow(i):
   b=h[i]['bits'];t=(b&0x7fffff)<<(8*((b>>24)-3));return (1<<256)//(t+1)
  assert score[j]==len(p)-1 and work[j]==sum(ow(i)for i in p-{j})
  pp=ix[bytes.fromhex(g['pruningPoint'])]if j else len(h)
  orig.append(' '.join(map(str,[g['hash'],g['bits'],g['timestamp'],g['blueScore'],g['blueWork'].zfill(48),g['daaScore'],pp,sp,rows(ps),rows(blue)])))
 prior_fixture=json.load(open(P/'archive-trusted-witness-loopback/FIXTURES.json'));owners=prior_fixture['full_rows'];trusted=prior_fixture['metadata_rows'];assert len(owners)==7 and len(trusted)==77
 txt=['KBSTREF1',str(len(h)),*orig,rows(owners),rows(trusted),str(len(CASES))]
 for high,part,sink,cut,proof,history,_ in CASES:txt.append(f'{high} {part} {sink} {cut} {proof} {rows(history)}')
 txt.append(str(len(TIMES)));txt.extend(f'{t} {s}'for t,s,_ in TIMES)
 b=('\n'.join(txt)+'\n').encode();out.write_bytes(b);return sha(b)
def stage(out):
 for p,h in UP.items():assert sha((R/p).read_bytes())==h,p
 prior['stage'](R,out)
 con=(R/'consensus/src/consensus/mod.rs').read_text();flow=(R/'protocol/flows/src/ibd/flow.rs').read_text();proc=(R/'consensus/src/pipeline/header_processor/processor.rs').read_text();tr=(R/'consensus/src/processes/traversal_manager.rs').read_text();req=(R/'protocol/flows/src/v10/request_antipast.rs').read_text()
 # Original exact arithmetic bound from the actual protocol flow.
 assert 'Some(self.ctx.config.mergeset_size_limit() * 4)' in req
 c=extract(con,'fn validate_pruning_points(&self');t=extract(flow,'async fn validate_staging_timestamps(')
 f=extract(flow,'async fn ibd_with_headers_proof(');line='self.sync_headers(&staging_session, syncer_virtual_selected_parent, pruning_point, relay_block).await?;'
 assert line in f;post=f.split(line,1)[1];assert post.strip().startswith('staging_session.async_validate_pruning_points(syncer_virtual_selected_parent).await?;') and post.rstrip().endswith('}')
 # Exact original condition, intentionally no write-batch substitute.
 x=extract(proc,'fn commit_header(');begin='if SortableBlock::new(ctx.hash, header.blue_work) > prev_hst';assert x.count(begin)==1
 cond=x.split(begin,1)[1].split('{',1)[0];cond=begin.removeprefix('if ')+cond;assert 'reachability::is_chain_ancestor_of(&staging, ctx.pruning_point, ctx.hash).unwrap()'in cond
 a=extract(tr,'pub fn antipast(');b=extract(tr,'fn antipast_traversal(')
 src='impl ConsensusReference<\'_>{\n'+c+'\n}\nimpl StageFlow{\n'+t+'\nasync fn post_sync(&self, staging_session:ConsensusProxy,syncer_virtual_selected_parent:Hash,pruning_point:Hash)->Result<Hash,ProtocolError>{'+post+'\n}\nimpl DagTraversalReference<\'_>{\n'+a+'\n'+b+'\n}\nfn hst_condition(ctx:HstCtx,header:HstHeader,prev_hst:SortableBlock,staging:Store)->bool{\n'+cond+'\n}\n'
 (out/'stage_gates_selected.rs').write_text(src)
 prefix=(C/'reference.rs').read_text().split('fn main(){',1)[0];(out/'reference.rs').write_text(prefix+(H/'reference_tail.rs').read_text())
 return dict(selected_sha256=sha(src.encode()),original_methods={'validate_pruning_points':sha(c.encode()),'validate_staging_timestamps':sha(t.encode()),'ibd_with_headers_proof_post_sync_tail':sha(post.encode()),'antipast':sha(a.encode()),'antipast_traversal':sha(b.encode()),'commit_header_tip_condition':sha(cond.encode())})
def compare(out):
 assert sha((B/'VERIFICATION.json').read_bytes())=='7dd4c5eba618e0d4d70f5e73dcfeed4c6ec743dd47b71cbfb2174381864e9739';prior_r=json.load(open(B/'FIXTURES.json'));prior_ranges=json.load(open(A/'FIXTURES.json'))['source_rosters']
 b=(out/'results.bin').read_bytes();assert b[:8]==b'KBSTOUT1';p=8
 def u():
  nonlocal p;assert p+8<=len(b);x=int.from_bytes(b[p:p+8],'little');p+=8;return x
 anti=[];model=[]
 for high in [320,655,657]:
  assert u()==high;j=[u()for _ in range(u())];assert j==prior_ranges[f'high{high}']['antipast_rows'];a,c,d=u(),u(),u();assert (a,c,d)==((1,257,256)if high==320 else (0,len(j),256));anti.append(dict(high=high,complete_count=len(j),complete_digest=sha(b''.join(int(x).to_bytes(8,'little')for x in j)),bounded_refused=bool(a),traversed_or_returned=c,bound=d,returned_if_bounded=[]if a else j))
 for high in [655,657]:
  x=[u()for _ in range(5)];q=prior_r['cases'][str(high)];assert x==[high,q['header_tip'],q['tip_changes'],q['ordinary'],q['trusted_overlap']];ld=sha((out/f'ledger-{high}.bin').read_bytes());assert ld==q['ledger_digest'];model.append(dict(high=high,header_tip=x[1],tip_changes=x[2],ordinary=x[3],overlap=x[4],ledger_sha256=ld))
 assert u()==len(CASES);result=[]
 names=['Pass','PointVsHeaderTip','PointVsSyncerSink','PointedHistory','Timestamp','ProofPoint']
 for i,(high,part,sink,cut,proof,history,g) in enumerate(CASES):
  x=[u()for _ in range(11)];assert x[:3]==[i,high,part] and x[4:6]==[sink,cut] and x[7]==proof and x[-1]==g,(i,x,g)
  tip=x[3];assert tip==(655 if part else 657);assert x[6]==cut
  result.append(dict(case=i,high=high,partial=bool(part),header_tip=tip,sink=sink,cutoff=cut,local_hst=x[6],proof=proof,history=history,staged_timestamp=x[8],local_timestamp=x[9],result=names[g],blood_boundary='IncompleteRange'if part else names[g]))
 assert u()==len(TIMES);t=[]
 for old,new,ok in TIMES:assert [u(),u(),u()]==[old,new,int(ok)];t.append(dict(current=old,staged=new,ok=ok))
 assert p==len(b)
 return dict(scope='Compiled original exact original archival source-only methods with in-memory adapters; no network, actual DB/status, consensus commitment, current state or admission',actual_original_rows=658,original_sample_rows=657,sample_digest=sha((out/'samples.bin').read_bytes()),result_sha256=sha(b),antipast=anti,model=model,cases=result,timestamp_controls=t,source_pruning_gate_archive_only=True,current_admission=False,actual_status=False,actual_staging_commit=False)
def main():
 a=argparse.ArgumentParser();a.add_argument('--stage',type=Path,required=True);a.add_argument('--rustc',type=Path,required=True);o=a.parse_args();d=o.stage;d.mkdir(parents=True,exist_ok=True)
 pin=fixture(d/'input.txt');st=stage(d);print('Original selected stage',st,flush=True)
 subprocess.run([str(o.rustc.resolve(strict=True)),'--edition=2024','-C','opt-level=1','-C','debuginfo=0',str(d/'reference.rs'),'-o',str(d/'reference')],check=True,env=dict(os.environ,RUSTC_BOOTSTRAP='1'))
 cmd=[str(d/'reference'),str(d/'input.txt'),str(d)];subprocess.run(cmd,check=True);r=compare(d);subprocess.run(cmd,check=True);r2=compare(d);assert r2==r
 r.update(st,input_sha256=pin,original_pins=UP,deterministic_original_repeat=True,original_binary_sha256=sha((d/'reference').read_bytes()),prior_selection_source_pins_sha256=sha((d/'source-pins.json').read_bytes()))
 (d/'report.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(json.dumps(r,indent=2))
if __name__=='__main__':main()
