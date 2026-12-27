"""Stage exact existing RPC projection code with only a typed header input
adaptation; no committed duplicate serializer, no second archive DB."""
import argparse,hashlib,pathlib as P,runpy,shutil,re
H=P.Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def once(s,a,b):
 assert s.count(a)==1,(a,s.count(a))
 return s.replace(a,b)
def pinned(root,ledger):
 for line in (H/ledger).read_text().splitlines():
  pin,name=line.split('  ');assert sha(root/name)==pin,name
def extract(root):
 pinned(root,'RPC-SOURCE-SHA256.txt')
 s=(root/'archive-dynamic-joint-rpc/query.blood').read_text()
 b=(root/'archive-dynamic-joint-rpc-body/body.blood').read_text()
 # Use actual parser, varint writer, request hash and error/wrapper code
 # byte-for-byte. The only omitted old definition is the unrelated old
 # dynamic joint store QView; no dependency on a separate store.
 p=s[:s.index('priv fn qheader(')]
 p=once(p,'namespace kaspa.archive_dynamic','namespace kaspa.archiveindex')
 p=once(p,'priv struct QView{priv history:kaspa.archive_history.History,priv joint:kaspa.dynamic_store.JointArchiveView}\n','')
 p=once(p,'priv const QCOUNT:u64=16\n','')
 p=once(p,'@derive(Copy,Eq)\npriv enum QError{Malformed,Unsupported,Identity,Bounds}\n','')
 hdr=s[s.index('priv fn qheader('):s.index('priv fn qblock(')]
 hdr=once(hdr,'priv fn qheader(b:kaspa.archive_history.Block)->Option<Vec<u8>>','priv fn qheader(preimage:[u8],id:[u8],root:[u8],sequence:[u8])->Option<Vec<u8>>')
 for old,new in [('b.header_preimage','preimage'),('b.id','id'),('b.utxo_root','root'),('b.sequence','sequence')]:hdr=hdr.replace(old,new)
 # Tx emitter is unchanged verbatim, including all field numbers, optional
 # byte defaults, bounds and canonical lowercase hex.
 body=b[b.index('@derive(Copy,Eq)'):b.index('priv fn qbody_block(')]
 # Existing current refusal messages, exact literal extraction.
 n=(root/'node-grpc-readonly-loopback/app/protocol.blood').read_text()
 stats=(root/'archive-dynamic-joint-rpc-stats/stats.blood').read_text()
 r1=re.search(r'make_error\("(Block is unadmitted archive evidence; authenticated context missing)"\)',n)
 r2=re.search(r'make_error\("(No authenticated local block)"\)',n)
 assert r1 and r2
 refusal='priv const UNADMITTED_REFUSAL:str="'+r1.group(1)+'";\npriv const UNKNOWN_BLOCK_REFUSAL:str="'+r2.group(1)+'";\n'
 refusal+=stats[stats.index('priv const COUNT_REFUSAL'):stats.index('priv fn qstats_parse')]
 return p+hdr+body+refusal
def stage(root,accepted,join,partition,prior,crash,query,d,cli=True,writer=False):
 pinned(query,'QUERY-PRIOR-SHA256.txt')
 runpy.run_path(str(query/'stage.py'),run_name='prior_query')['stage'](root,accepted,join,partition,prior,crash,d,cli,writer)
 if writer:return
 # Original index query CLI's hex helper is only in its separate
 # entrypoint; use the exact same helper once, not new serializer logic.
 old=(query/'query.blood.entry').read_text()
 hx=old[old.index('priv fn hex('):old.index('priv fn q(')]
 (d/'index/rpc_existing.blood').write_text(extract(root)+'\n'+hx)
 shutil.copyfile(H/'rpc_join.blood',d/'index/rpc_join.blood')
 shutil.copyfile(H/'rpc_tests.blood',d/'index/rpc_tests.blood')
 if cli:(d/'index/query_cli.blood').write_text((H/'rpc_cli.blood.entry').read_text())
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('dest',type=P.Path)
 for n in ('blood-port','accepted','join','partition','prior','crash','query'):p.add_argument('--'+n,type=P.Path,required=True)
 p.add_argument('--owner-only',action='store_true');p.add_argument('--writer-only',action='store_true');a=p.parse_args()
 stage(*(getattr(a,n).resolve() for n in ('blood_port','accepted','join','partition','prior','crash','query','dest')),not a.owner_only,a.writer_only)
