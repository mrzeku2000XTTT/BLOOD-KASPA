#!/usr/bin/env python3
"""Exact original prior archive/selection/recovery fixtures and RPC schema projections."""
import argparse,gzip,hashlib,json,os,re,runpy,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent
def sha(b):return hashlib.sha256(b).digest()
def pin(p,h):
 b=p.read_bytes();assert sha(b).hex()==h,p;return b
def var(n):
 b=bytearray()
 while n>127:b.append((n&127)|128);n>>=7
 b.append(n);return bytes(b)
def field(n,b):return var(n*8+2)+var(len(b))+b
def scalar(n,v):return var(n*8)+var(v) if v else b''
def fields(b):
 p=0
 def read():
  nonlocal p
  n=0
  for i in range(10):
   c=b[p];p+=1;n|=(c&127)<<(7*i)
   if c<128:return n
  raise ValueError('varint')
 while p<len(b):
  k=read()
  if k%8==2:
   n=read();assert p+n<=len(b);yield k//8,b[p:p+n];p+=n
  elif k%8==0:yield k//8,read()
  else:raise ValueError('field')
def verify_codec():
 s=pin(P/'node-grpc-readonly-loopback/app/protocol.blood','e992ae76cf8fd6f19310bc3605b2f1d8bc9046176659d2f7c06a287a0c1165ee').decode()
 expected='// Exact source subset from previous RPC lab; no transport or state issuer.\nnamespace kaspa.rpc_lab\n'
 expected+=s[s.index('pub const MAX_MESSAGE:'):s.index('pub const MAX_CALLS:')]
 expected+=s[s.index('@derive(Copy)\nstruct Var'):s.index('priv fn make_header(')]
 expected+=s[s.index('priv fn make_error('):s.index('pub fn dispatch(')]
 assert (H/'codec.blood').read_text()==expected
 s=pin(P/'tn10-wallet-index-rpc/app/index_rpc.blood','8c122d77608a64853c679b4d50a337274e218008a91bf995413963fa3136f50b').decode()
 assert (H/'wallet_inspect.blood').read_text()==s[:s.index('priv fn put(mut o:')]
def fixture(source,upstream,root,temp):
 hx=bytes.fromhex
 for n,d in [
 ('rpc/service/src/service.rs','0b0a85b1f6dd61bcd916d9b4d0f825e0dc586b51c15fb9eb9f258c9a111ce079'),
 ('rpc/service/src/converter/consensus.rs','b73e3e4ced7073469aef74664a4818e57a48e5bee6e225117d64c3dbf978e810'),
 ('consensus/src/consensus/mod.rs','4ac6d5b83a335dec49071886130e4abc01b4558fd64ac71449a0262b0403814d'),
 ('rpc/core/src/error.rs','4e4a221d24a66a2b15826932fa0f57d283bad742a3ea7ff4e293f9afa43c605b'),
 ('consensus/core/src/errors/consensus.rs','d351cf86e452e19b6feeed007b022a849eb17ed45ba0a4e111f1fa5bcaabe163'),
 ('rpc/grpc/core/proto/rpc.proto','0527905aee91dd1f65615e2ab1147794d8f1a73f38f0989fafe23618a75dec06'),
 ('rpc/grpc/core/proto/messages.proto','d94b75a4b67e7d087353869b94b79a48b503716a54be3edfc6707d344651a31e'),
 ('rpc/grpc/core/src/convert/header.rs','bedaa6245d9f3ad60496888b7e1be4b2e6570e79eda5a5aec5c1990c655f91f2'),
 ('rpc/grpc/core/src/convert/tx.rs','8894e6ba0615eb1ef0ef3e775fe21cecc126cea9b501afde2a65b8035e4cddc8'),
 ('rpc/core/src/model/hex_cnv.rs','2c0617c89d3c210f92e0726e32347630ec296b3eb7bb043695e9957e1a12771a')]:pin(upstream/n,d)
 prior=runpy.run_path(str(P/'next-tn10-archive-index-recovery/verify.py'))
 src=prior['fixture'](source,upstream,root,temp).split('test "pure archive index',1)[0]
 src=src.replace('namespace kaspa.tn10_archive_index','namespace kaspa.rpc_lab',1).replace('hex(','unhex(')
 src=src.replace('Vec<Raw>','Vec<kaspa.tn10_archive_index.Raw>').replace('Raw{id:','kaspa.tn10_archive_index.Raw{id:')
 # Exact original archival selected header values independently translated
 # to official RpcBlockHeader message (not a fabricated full RPC block).
 arch=source/'testing/integration/testdata/dags_for_json_tests/goref_custom_pruning_depth/blocks.json.gz'
 pin(arch,'b52e16ae7d88d457426ed1e9180e2b3d98f6629331b0e3d7db57d2b62d286970')
 with gzip.open(arch,'rt')as f:
  cfg=json.loads(next(f));hs=[json.loads(next(f))['header']for _ in range(321)]
 assert cfg['skip_proof_of_work']
 r=json.loads(pin(source/'blood-port/archive-pruning-finality-authority/source-receipt.json','d972056c5c0224412b607ed05d77f6adccdf38299b71f3eb3c31516b4109d178'))
 seg=list(reversed(r['scenarios'][0]['segment']));assert len(seg)==68
 protoc=shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13');assert protoc
 schema=upstream/'rpc/grpc/core/proto'
 def pack(kind,desc,file='rpc.proto'):
  return subprocess.check_output([protoc,'--experimental_allow_proto3_optional',f'-I{schema}',f'--encode=protowire.{kind}',file],input=desc.encode())
 def pbheader(h):
  b=scalar(1,h['version'])
  for n,k in [(3,'hashMerkleRoot'),(4,'acceptedIdMerkleRoot'),(5,'utxoCommitment')]:b+=field(n,h[k].encode())
  for n,k in [(6,'timestamp'),(7,'bits'),(8,'nonce'),(9,'daaScore')]:b+=scalar(n,h[k])
  b+=field(10,format(int(h['blueWork'],16),'x').encode())
  for lv in h['parentsByLevel']:b+=field(12,b''.join(field(1,i.encode())for i in lv))
  b+=scalar(13,h['blueScore'])+field(14,h['pruningPoint'].encode())+field(15,h['hash'].encode());return b
 def hdrtext(h):
  return ' '.join([f'{k}: {h[k]}'for k in ['version','timestamp','bits','nonce','daaScore','blueScore']]+[f'{k}: "{h[k]}"'for k in ['hashMerkleRoot','acceptedIdMerkleRoot','utxoCommitment','pruningPoint','hash']]+[f'blueWork: "{int(h["blueWork"],16):x}"']+['parents { '+' '.join(f'parentHashes: "{x}"'for x in lv)+' }'for lv in h['parentsByLevel']])
 headers=[pbheader(hs[i])for i in seg];samples=[0,1,2,12,20,31,45,67]
 for i in samples:assert pack('RpcBlockHeader',hdrtext(hs[seg[i]]))==headers[i]
 # Independently parse exact previously verified public original
 # point206 two chunks, then project every original UTXO.
 chunktext=pin(P/'next-tn10-pruning-snapshot-staging/fixtures.blood','cea52b19d402cf9eb1c1428492fc6703f22bacdc9f28a56ff36304873b87b29c').decode()
 chunks=[bytes.fromhex(re.search(r'fn archive_chunk'+str(i)+r'\(\)->Vec<u8>\{unhex\(b"([0-9a-f]+)"\)\}',chunktext)[1])for i in (0,1)]
 u=[]
 for ch in chunks:
  for n,b in fields(ch):
   assert n==1;o=dict(fields(b));out=dict(fields(o[1]));tid=dict(fields(out[1]))[1];ix=out.get(2,0)
   val=dict(fields(o[2]));sp=dict(fields(val[2]))
   amount=val.get(1,0);script=sp.get(1,b'');ver=sp.get(2,0);daa=val.get(3,0);coin=val.get(4,0);cov=dict(fields(val[5]))[1]if 5 in val else b''
   scr=scalar(1,ver)+(field(2,script.hex().encode())if script else b'')
   wire=scalar(1,amount)+field(2,scr)+scalar(3,daa)+scalar(4,coin)+(field(6,cov.hex().encode())if cov else b'')
   desc=f'amount: {amount} scriptPublicKey {{ version: {ver} scriptPublicKey: "{script.hex()}" }} blockDaaScore: {daa} isCoinbase: {str(bool(coin)).lower()}'
   if cov:desc+=f' covenant_id: "{cov.hex()}"'
   u.append((tid,ix,amount,daa,script,coin,wire,desc))
 assert len(u)==198 and len({(x[0],x[1])for x in u})==198
 us=[0,1,20,42,98,99,145,197]
 for i in us:assert pack('RpcUtxoEntry',u[i][7])==u[i][6]
 print('RPC schema exact independent projections: 68 header and 198 UTXO records; official protoc differential',len(samples),'headers +',len(us),'UTXO entries',flush=True)
 # Source/actual prior official live reference semantic evidence:
 # GetBlock absent -> typed error, false sync -> no success claims;
 # GetHeaders unimplemented, UTXO index unavailable; fresh TN10 block
 # absent text is NOT recycled to claim global absence on our unsynced view.
 ref=json.loads(pin(P/'node-rpc-rust-reference/VERIFICATION.json','60b3130d063e99c2fff20cea0e4998f99c8a08291f65bedf1ffeacc53d6df42c'))['reference']['replies']
 assert 'cannot find header ' in ref['unknown_block']['protoc_text'] and 'cannot find header ' in ref['unadmitted_archived_block']['protoc_text']
 assert ref['sync_status']['protoc_text']=='id: 4\ngetSyncStatusResponse {\n}\n'
 request=lambda n,i,p:scalar(101,i)+field(n,p)
 error=lambda n,i,m:scalar(101,i)+field(n,field(1000,field(1,m.encode())))
 wallet=json.loads(pin(P/'tn10-wallet-index-rpc/rpc-fixture-manifest.json','d6aa3e28dab07c161516ac74782d26aef561a823524dfafff9a6615f62030b90'))
 assert wallet['noindex_error']=='Method unavailable. Run the node with the --utxoindex argument.'
 cases=[(bytes.fromhex(x['request']),bytes.fromhex(x['response']))for x in wallet['cases']]
 cases.append((request(1094,4,b''),bytes.fromhex(ref['sync_status']['wire_hex'])))
 point=hs[206]['hash'];unknown='00'*32
 cases += [(request(1025,80,field(1,point.encode())),error(1026,80,'Archived block only; no authenticated current Testnet 10 consensus header')),
           (request(1025,81,field(1,unknown.encode())+scalar(3,1)),error(1026,81,'Current Testnet 10 header unavailable: archive-only diagnostic')),
           (request(1047,82,field(1,point.encode())+scalar(2,4)+scalar(3,1)),error(1048,82,'Not implemented')),
           (request(1029,83,field(1,point.encode())+scalar(2,1)),error(1030,83,'Current virtual chain unavailable: no authenticated current virtual state'))]
 for req,reply in cases:
  # Decode every response under the exact official envelope schema.
  out=subprocess.check_output([protoc,'--experimental_allow_proto3_optional',f'-I{schema}','--decode=protowire.KaspadResponse','messages.proto'],input=reply)
  assert (b'error {'in out)or(b'getSyncStatusResponse' in out)
 malformed=[request(c['field'],123,hx(c['payload']))for c in wallet['malformed']]
 malformed += [hx(wallet['malformed_envelope']),request(1025,1,field(1,b'abc')),request(1094,1,b'\x08\x01'),request(1047,1,field(1,point.encode())+field(1,point.encode()))]
 print('current-facing comparisons',len(cases),'official-schema exact replies and',len(malformed),'malformed controls; no current archive payload',flush=True)
 lit=lambda b:'unhex(b"'+b.hex()+'")'
 src+='fn headers_pb()->Vec<Vec<u8>>{['+','.join(lit(b)for b in headers)+']}\n'
 src+='struct OutCase{id:Vec<u8>,idx:u32,amount:u64,daa:u64,wire:Vec<u8>,script:Vec<u8>,coin:bool}\n'
 src+='fn utxo_cases()->Vec<OutCase>{['+','.join(f'OutCase{{id:{lit(t)},idx:{i},amount:{amt},daa:{daa},wire:{lit(w)},script:{lit(sc)},coin:{str(bool(co)).lower()}}}'for t,i,amt,daa,sc,co,w,_ in u)+']}\n'
 src+='fn requests()->Vec<Vec<u8>>{['+','.join(lit(req)for req,out in cases)+']}\n'
 src+='fn responses()->Vec<Vec<u8>>{['+','.join(lit(out)for req,out in cases)+']}\n'
 src+='fn malformed_requests()->Vec<Vec<u8>>{['+','.join(lit(req)for req in malformed)+']}\n'
 src+='fn denied_submit()->Vec<u8>{'+lit(request(1020,90,b''))+'}\n'
 src+='''
test "pure official header projection and prior bounded envelope type"{
 let raw=archive_records();let expected=headers_pb()
 for i in [0u64,1,20,67]{
  let x=raw[i];let .Some(h)=kaspa.header.parse_preimage(x.canonical) else{assert false;return}
  let r=kaspa.tn10_archive_index.Record{index:i,id:x.id.clone(),canonical:x.canonical.clone(),root:h.utxo_commitment.clone(),
   sequence:h.accepted_id_merkle_root.clone(),body_root:h.hash_merkle_root.clone(),score:h.blue_score,daa:h.daa_score,selected_parent:.None,archival_only:true}
  assert header_payload(r)==.Some(expected[i].clone())
 }
 assert parse_req(requests()[0]).is_some()
}
test "native archive RPC read-only exact recovered headers, scoped outpoints, locator and current refusals"{
 provide {std.sys.Host}{
  let root=isolated_root();let .Some(ar)=kaspa.tn10_atomic_recovery.paths(root) else{assert false;return}
  let .Ok(c)=kaspa.tn10_atomic_pruning.open_archival(archive_wire(),archive_pin()) else{assert false;return}
  let s=spec();let hm=history_manifest();let um=snapshot_manifest()
  let .Some(h)=make_history(hm) else{assert false;return};let .Some(u)=make_snapshot(um) else{assert false;return}
  let .Ok(j)=kaspa.tn10_atomic_pruning.prepare(c,s,expected_pair(),hm,h,um,u) else{assert false;return}
  let .Ok(p)=kaspa.tn10_atomic_recovery.begin(ar,c,s,expected_pair(),h,u,j) else{assert false;return}
  assert kaspa.tn10_atomic_recovery.commit(p) is .Ok
  let .Ok(recovered)=kaspa.tn10_atomic_recovery.reopen(ar,c,s,expected_pair(),hm,um,chunks()) else{assert false;return}
  let raw=archive_records();let .Ok(plan)=kaspa.tn10_archive_index.prepare(recovered,raw,expected_index()) else{assert false;return}
  let .Some(ip)=kaspa.tn10_archive_index.paths(root) else{assert false;return}
  assert kaspa.tn10_archive_index.initialize(ip,recovered,plan) is .Ok
  // Exact original previously recovered disk pair and independent index
  // freshly reopened inside diagnostic adapter; no old query view used.
  let .Ok(v)=reopen_archive(root,c,s,expected_pair(),hm,um,chunks(),expected_index()) else{assert false;return}
  let q=archive_scope(v);assert q.archival_only&&!q.current_synced&&!q.current_utxo_index_available&&q.index_pin==expected_index()
  let expected=headers_pb()
  for i in 0..68{
   let .Ok(r)=archive_header(v,raw[i].id,false) else{assert false;return}
   assert r.rpc_header==expected[i]&&r.record.canonical==raw[i].canonical&&!r.transactions_exposed&&!r.current_consensus_authenticated
  }
  assert archive_header(v,raw[67].id,true) is .Err(.BodyUnavailable)
  assert archive_header(v,unknown_archive(),false) is .Err(.Unavailable)
  let expected_loc=oracle_cases()
  for x in expected_loc{
    if (x.low==0&&x.high==67)||(x.low==20&&x.high==19)||(x.low==67&&x.high==67){
      let res=archive_locator(v,raw[x.low].id,raw[x.high].id)
      if x.low>x.high{assert res is .Err(.Reversed)}
      else{
        let .Ok(l)=res else{assert false;return}
        assert l.hashes.len()==x.path.len()&&l.scope.archival_only
        for i in 0..l.hashes.len(){assert l.hashes[i]==raw[x.path[i]].id}
      }
    }
  }
  let tng=unhex(b"f896a3034873be1739fc4359236899fd3d65d2bc94f9780df0d0da3eb1cc4370")
  assert archive_header(v,tng,false) is .Err(.Unavailable)&&archive_locator(v,tng,tng) is .Err(.Unavailable)
  for e in utxo_cases(){
    let .Ok(r)=archive_outpoint(v,e.id,e.idx) else{assert false;return}
    let .Some(a)=r.entry else{assert false;return}
    assert a.amount==e.amount&&a.script==e.script&&a.block_daa_score==e.daa&&a.is_coinbase==e.coin
    assert r.rpc_utxo==.Some(e.wire.clone())&&!r.absence_only_within_archive&&!r.current_membership_proven
  }
  let .Ok(missing)=archive_outpoint(v,Vec.filled(32,0u8),4294967295) else{assert false;return}
  assert missing.entry.is_none()&&missing.rpc_utxo.is_none()&&missing.absence_only_within_archive&&!missing.current_membership_proven
  assert archive_outpoint(v,[1],0) is .Err(.Malformed)
  let req=requests();let resp=responses()
  for i in 0..req.len(){
    let x=dispatch_current(v,req[i]);let .Message(b)=x else{assert false;return};assert b==resp[i]
  }
  for w in malformed_requests(){assert dispatch_current(v,w) is .Malformed}
  assert dispatch_current(v,denied_submit()) is .Unsupported
  // Subsequent read-only reopen must not accept changed root/pair/index.
  assert reopen_archive(root,c,s,expected_pair(),hm,um,chunks(),[0]) is .Err(.Read)
  let wpath="${root}/archive-utxo.wal";let witness=std.sys.Fs.read(wpath)?;let cut=cp(witness[0..witness.len()-1])
  std.sys.Fs.write_durable(wpath,cut,std.os.SyncMode.Stable)?
  assert reopen_archive(root,c,s,expected_pair(),hm,um,chunks(),expected_index()) is .Err(.Read)
  assert std.sys.Fs.read(wpath)?==cut
  std.sys.Fs.write_durable(wpath,witness,std.os.SyncMode.Stable)?
 }
}
'''
 # Previous fixture unknown_archive uses raw bytes helpers; all actual
 # hex literals use unhex, distinct from reused encoding hex().
 return src
def run(a):
 verify_codec()
 for row in (H/'SOURCE-SHA256.txt').read_text().splitlines():
  h,n=row.split('  ');pin(P/n,h)
 with tempfile.TemporaryDirectory(prefix='blood-archive-pair-',dir='/tmp')as root,tempfile.TemporaryDirectory(prefix='tn10-rpc-archive-recovery-')as tmp:
  d=Path(tmp);names=['storage-codec','storage-value','utxo-state','utxo-persistence','utxo-commitment','storage-journal','pruning-utxo-import',
   'peer-block-body-transport/body','peer-block-body-transport/deps/transaction-codec','peer-block-body-transport/deps/merkle',
   'peer-block-body-transport/deps/peer-header/transport','peer-block-body-transport/deps/peer-header/deps/header-parser',
   'peer-message-stream/deps/grpc-record','pruning-trusted-data-transport','core-workspace/address']
  for n in names:
   p=d/n;p.mkdir(parents=True)
   for f in (P/n).glob('*.blood'):
    if not any(x in f.name for x in ['test','fixture','vector','oracle']):shutil.copyfile(f,p/f.name)
  for n,prior,src in [('trusted-stage','next-tn10-trusted-history-staging','staging.blood'),
                       ('snapshot-stage','next-tn10-pruning-snapshot-staging','staging.blood'),
                       ('combined','next-tn10-atomic-pruning-stage-review','atomic.blood'),
                       ('durable','next-tn10-atomic-pruning-recovery','recovery.blood'),
                       ('index','next-tn10-archive-index-recovery','index.blood')]:
   p=d/n;p.mkdir();names.append(n)
   for f in ('package.blood',src):shutil.copyfile(P/prior/f,p/f)
  p=d/'envelope';p.mkdir();names.append('envelope')
  (p/'package.blood').write_text('Package{name:"kaspa_peer_message_stream",src:".",caps:[],deps:[Dep{name:"kaspa_grpc_record"}]}\n')
  shutil.copyfile(P/'peer-message-stream/stream/envelope.blood',p/'envelope.blood')
  p=d/'rpc';p.mkdir();names.append('rpc')
  for f in ('package.blood','codec.blood','wallet_inspect.blood','archive.blood'):shutil.copyfile(H/f,p/f)
  (p/'tests.blood').write_text(fixture(a.source,a.upstream,root,d))
  def ws():(d/'workspace.blood').write_text('Workspace {members:'+json.dumps(names)+',toolchain:"0.0.22"}\n')
  ws();env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'),TMPDIR=tmp)
  def execute(*c):subprocess.run([a.blood,*c],cwd=d,env=env,check=True)
  execute('check');execute('lint','rpc')
  if a.engine in ('vm','both'):execute('test','rpc','--engine','vm','-k','pure','--timeout','120')
  if a.engine in ('native','both'):
   execute('test','rpc','--engine','native','--timeout','360')
   f=sorted(Path(root).iterdir());assert len(f)==10 and all(x.is_file()and not x.is_symlink()for x in f)
   for x in f:print(x.name,len(x.read_bytes()),sha(x.read_bytes()).hex(),flush=True)
  p=d/'rogue';p.mkdir();names.append('rogue')
  (p/'package.blood').write_text('Package{name:"rogue_archive_rpc",src:".",caps:[.Fs],deps:[Dep{name:"kaspa_tn10_archive_rpc_recovery",caps:[.Fs]}]}')
  (p/'forge.blood').write_text('namespace unrelated.consumer\npub fn forge(x:kaspa.rpc_lab.ArchiveView)->kaspa.rpc_lab.ArchiveView{kaspa.rpc_lab.ArchiveView{scope:x.scope,index:x.index,utxo:x.utxo}}')
  ws();z=subprocess.run([a.blood,'check'],cwd=d,env=env,capture_output=True,text=True)
  assert z.returncode!=0 and 'privacy_violation:' in z.stdout+z.stderr,z.stdout+z.stderr
  print('external ArchiveView construction refused')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--upstream',required=True,type=Path);p.add_argument('--blood',default='blood');p.add_argument('--engine',choices=['vm','native','both'],default='both');run(p.parse_args())
