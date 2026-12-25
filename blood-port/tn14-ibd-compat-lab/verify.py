"""Pure TN14/v12 packet/flow interoperability using pinned protoc + Rust bodies."""
import argparse,hashlib,json,os,re,shutil,subprocess,tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;PIN='e14645cb9ff99d0d01ad10f3ac5833a7791ee2ff'
PINS={'protocol/flows/src/ibd/quhash.rs':'7e7c8dbcca089d8db68183ea4616039c86ff970e466897fcf725255c80b314ac','protocol/flows/src/v12/mod.rs':'9748cfd11e5e669efb6f2ee3d973f30eca2af6abc2d43a622286da980b73bc43','protocol/flows/src/ibd/streams.rs':'3fa33035e3c96e3939aaacdf4911fc4f0c981600b0fb0baeb410e7932a74a7a8','protocol/p2p/proto/p2p.proto':'eacba20db133db5fa9aabb2037d604b54c874fa68c210c8b8868dd3e69eae2fb','protocol/p2p/proto/messages.proto':'22b10b6ff053115227c074e54b6252206d1f14b2d588e80fdeaa17d2099adf5c'}
def run(up,d,blood,rustc,protoc):
 for path,ref in PINS.items():assert hashlib.sha256((up/path).read_bytes()).hexdigest()==ref,(path,'reference drift')
 src=(up/'protocol/flows/src/ibd/quhash.rs').read_text();prefix=src[src.index('fn bucket_prefix('):src.index('async fn run_import')]
 window=src[src.index('#[derive(Default)]\nstruct QuHashUtxoWindow'):src.index('#[cfg(test)]')]
 constants=[re.search(r'const '+sym+r': usize = \d+;', (up/path).read_text())[0]for path,sym in [('protocol/flows/src/v12/mod.rs','MAX_UTXOS_PER_CHUNK'),('protocol/flows/src/ibd/streams.rs','IBD_BATCH_SIZE')]]
 r='''#![allow(dead_code)]\nconst HASH_SIZE:usize=32; struct Hash([u8;32]);impl Hash{fn from_bytes(b:[u8;32])->Self{Self(b)}}\nenum ProtocolError{ Other(&'static str) }\n'''+prefix+window+'\n'+'\n'.join(constants)+'''
fn main(){let args:Vec<String>=std::env::args().skip(1).collect();
 if args[0]=="bounds"{for i in 0..=128 {match bucket_prefix(i){Some(h)=>println!("{}",h.0.iter().map(|x|format!("{x:02x}")).collect::<String>()),None=>println!("none")}}}
 else{let mut w=QuHashUtxoWindow::default();for arg in &args[1..]{match w.receive_chunk(arg.parse().unwrap()){Ok(false)=>println!("Accepted"),Ok(true)=>println!("CreditDue"),Err(ProtocolError::Other(m))=>{println!("{}",if m.contains("terminal"){"AfterEmpty"}else{"ChunkLimit"});break}}}}
}'''
 (d/'oracle.rs').write_text(r);subprocess.run([rustc,'--edition=2021',d/'oracle.rs','-o',d/'oracle'],check=True)
 bounds=subprocess.check_output([d/'oracle','bounds'],text=True).splitlines();assert len(bounds)==129 and bounds[-1]=='none'
 schema=up/'protocol/p2p/proto';enc=[protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto']
 def pkt(text):return list(subprocess.check_output(enc,input=text.encode()))
 def bs(hex):return '"'+''.join(chr(92)+'%03o'%x for x in bytes.fromhex(hex))+'"'
 point='37'*32
 def req(lo=None,hi=None,pr=point):
  return pkt('requestPruningPointUtxoRange {'+' '.join(k+' { bytes:'+bs(v)+'}'for k,v in [('pruningPointHash',pr),('startOutpointPrefix',lo),('endOutpointPrefix',hi)] if v is not None)+'}')
 def vec(s):return '[]' if s=='none' else str(list(bytes.fromhex(s)))
 (d/'app').mkdir();shutil.copyfile(H/'package.blood',d/'app/package.blood');shutil.copyfile(H/'range.blood',d/'app/range.blood')
 (d/'workspace.blood').write_text('Workspace{members:["app"]}\n');c=['namespace kaspa.tn14_ibd_range',f'priv fn p()->Vec<u8>{{{vec(point)}}}'];net='"kaspa-testnet-14"'
 for i in range(128):
  lo,hi=bounds[i:i+2];w=req(lo,None if hi=='none' else hi)
  c.extend([f'test "protoc range and compiled Rust bucket {i}"{{',
   f' let .Ok(c)=open({net},12,p(),{w}) else{{assert false;return}}',
   f' assert start_prefix(c)=={vec(lo)} && end_prefix(c)=={vec(hi)} && !root_import_allowed(c)','}'])
 base=req(bounds[0],bounds[1]);done=pkt('donePruningPointUtxoSetChunks{}');wrong_done=pkt('DoneHeaders{}')
 opening=f'let .Ok(c)=open({net},12,p(),{base}) else{{assert false;return}}'
 rejects=[(net,11,base,'Version'),('"kaspa-testnet-10"',12,base,'Network'),(net,12,req(bounds[0],None,'14'*32),'Point'),(net,12,req(bounds[1],bounds[0]),'Range'),(net,12,req(bounds[1],bounds[1]),'Range'),(net,12,req(None,bounds[1]),'Wire'),(net,12,req(bounds[0],None,None),'Wire'),(net,12,pkt('requestPruningPointQuHash {}'),'Wire'),(net,12,base+[0],'Wire'),(net,12,base[:-1],'Wire')]
 for i,(n,v,w,e) in enumerate(rejects):c += [f'test "profile and wire gate {i}" {{assert open({n},{v},p(),{w}) is .Err(.{e})}}']
 # Use big-endian increasing txid bytes inside bucket zero; output keys append actual u32 LE.
 c+=['priv fn keys(start:u64,n:u64)->Vec<Vec<u8>>{let out:Vec<Vec<u8>>=[];for i in 0..n{let t:Vec<u8>=[];for _ in 0..24{t.push(0)};for j in 0..8{t.push((((start+i)>>(8*(7-j)))&255).to_u8())};let .Some(k)=outpoint_key(t,0) else{return []};out.push(move k)};move out}']
 counts=[[1]*98+[0,1],[1]*99+[1],[0,0],[1000,0],[1001],[0,1001],[1]*99+[0]]
 for i,ns in enumerate(counts):
  verdicts=subprocess.check_output([d/'oracle','window',*map(str,ns)],text=True).splitlines()
  c.extend([f'test "compiled Rust UTXO window sequence {i}"{{',opening,' let start:u64=0'])
  # Compress consecutive identical calls so Blood test AST stays small.
  import itertools
  for (count,ans),group in itertools.groupby(zip(ns,verdicts),lambda p:p):
   rep=sum(1 for _ in group);term='.Ok(.'+ans+')' if ans in ('Accepted','CreditDue') else '.Err(.'+ans+')'
   c.append(f' for _ in 0..{rep}{{assert accept_keys(mut c,p(),keys(start,{count})) is {term};start+={count}}}')
  c+=[' assert !root_import_allowed(c)','}']
 c.extend(['test "range order survives chunks including LE ordering and equal txid" {',opening,
  ' let l=start_prefix(c);let .Some(a)=outpoint_key(l,256) else{assert false;return};let .Some(b)=outpoint_key(l,1) else{assert false;return}',
  ' assert a[32..36]==[0u8,1,0,0] && b[32..36]==[1u8,0,0,0]',
  ' assert accept_keys(mut c,p(),[a]) is .Ok(.Accepted);assert accept_keys(mut c,p(),[b.clone()]) is .Ok(.Accepted)',
  ' assert accept_keys(mut c,p(),[b.clone()]) is .Err(.Order);assert phase(c)==.Failed','}',
  'test "strict upper bound and changed pruning point" {',opening,' let .Some(k)=outpoint_key(end_prefix(c),0) else{assert false;return};assert accept_keys(mut c,p(),[k]) is .Err(.Outside)','}',
  'test "scope changes terminal" {',opening,' assert accept_keys(mut c,[0u8;32],[]) is .Err(.Point);assert phase(c)==.Failed','}',
  'test "finish records only; no state authority" {',opening,f' assert end(mut c,p(),{done}) is .Ok;assert phase(c)==.FinishedEvidence;assert !root_import_allowed(c);assert accept_keys(mut c,p(),[]) is .Err(.Phase)','}'])
 c+=['test "wrong completion and malformed key" {',opening,f' assert end(mut c,p(),{wrong_done}) is .Err(.Wire)','}',
  'test "malformed projected key" {',opening,' assert accept_keys(mut c,p(),[[3u8]]) is .Err(.KeyShape)','}']
 (d/'app/generated.blood').write_text('\n'.join(c)+'\n')
 env=dict(os.environ,BLOOD_OFFLINE='1',BLOOD_TOOLCHAIN_AUTO='0',BLOOD_NO_VERDICT_CACHE='1',BLOOD_PKG_CACHE=str(d/'cache'))
 for argv in [['check','app'],['lint','app'],['test','app','--engine','vm'],['test','app','--engine','native','--release']]:
  p=subprocess.run([blood,*argv],cwd=d,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);print(p.stdout,flush=True);p.check_returncode()
 print(json.dumps(dict(target=PIN,protoc_bucket_ranges=128,wire_profile_refusals=len(rejects),compiled_window_sequences=len(counts),order_scope_tests=6,cases_per_engine=151)))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('source',type=Path);a=p.parse_args()
 with tempfile.TemporaryDirectory(prefix='tn14-range-blood-') as w:run(a.source.resolve(),Path(w),os.environ.get('BLOOD','blood'),os.environ.get('RUSTC','rustc'),os.environ.get('PROTOC')or shutil.which('protoc')or shutil.which('vtkprotoc-pv5.13'))
