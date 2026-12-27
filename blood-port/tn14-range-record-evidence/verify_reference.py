"""Offline reference rebuild. Compiles exact extracted original P2P and wRPC functions against Borsh 1.8.1 itself.
Requires already-downloaded public refs; never fetches or dials.
"""
import argparse,hashlib,json,subprocess,tarfile,tempfile
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--upstream',type=Path,required=True);p.add_argument('--borsh-crate',type=Path,required=True);p.add_argument('--workflow-crate',type=Path,required=True)
p.add_argument('--rustc',default='rustc');p.add_argument('--protoc',default='protoc')
a=p.parse_args();H=Path(__file__).resolve().parent;F=json.loads((H/'fixtures.json').read_text());oracle=(H/'oracle.rs').read_text()
assert __debug__
for rel,want in F['source_pins'].items():
 assert hashlib.sha256((a.upstream/rel).read_bytes()).hexdigest()==want,rel
def grab(src,pat):
 i=src.index(pat);b=src.index('{',i);depth=0
 for j in range(b,len(src)):
  if src[j]=='{':depth+=1
  elif src[j]=='}':
   depth-=1
   if depth==0:return src[i:j+1]
 raise ValueError(pat)
checks={
 'protocol/p2p/src/convert/tx.rs':['impl From<Hash> for protowire::TransactionId','impl From<&TransactionOutpoint> for protowire::Outpoint','impl From<&ScriptPublicKey> for protowire::ScriptPublicKey','impl TryFrom<protowire::TransactionId> for TransactionId','impl TryFrom<protowire::Outpoint> for TransactionOutpoint','impl TryFrom<protowire::ScriptPublicKey> for ScriptPublicKey','impl TryFrom<protowire::UtxoEntry> for UtxoEntry','impl TryFrom<protowire::OutpointAndUtxoEntryPair> for (TransactionOutpoint, UtxoEntry)'],
 'protocol/p2p/src/convert/utxo.rs':['impl From<&UtxoEntry> for protowire::UtxoEntry','impl From<(&TransactionOutpoint, &UtxoEntry)> for protowire::OutpointAndUtxoEntryPair'],
 'protocol/p2p/src/convert/hash.rs':['impl From<Hash> for protowire::Hash','impl TryFrom<protowire::Hash> for Hash'],
 'protocol/p2p/src/convert/messages.rs':['impl TryFrom<protowire::PruningPointUtxoSetChunkMessage> for Vec<(TransactionOutpoint, UtxoEntry)>'],
 'rpc/core/src/model/tx.rs':['impl Serializer for RpcUtxoEntry','impl Serializer for RpcTransactionOutpoint','impl From<UtxoEntry> for RpcUtxoEntry'],
 'consensus/core/src/tx/script_public_key.rs':['impl BorshSerialize for ScriptPublicKey']}
for path,patterns in checks.items():
 for pat in patterns:assert grab((a.upstream/path).read_text(),pat) in oracle,pat
assert hashlib.sha256(a.workflow_crate.read_bytes()).hexdigest()=='659a3729afffa37343e7b2cd6ed8e398adb54fdf9fa578eeebd017a6f0fcf56b'
with tarfile.open(a.workflow_crate) as t:
 macro=t.extractfile('workflow-serializer-0.19.0/src/macros.rs').read().decode();assert grab(macro,'macro_rules! store') in oracle
assert hashlib.sha256(a.borsh_crate.read_bytes()).hexdigest()=='553c5d846a6ba5150c65e3b1b8ec073bcf1abc20f9b7220de384a4443ea4e20a'
with tempfile.TemporaryDirectory(prefix='tn14-reference-') as td:
 d=Path(td)
 with tarfile.open(a.borsh_crate) as t:
  for m in t:
   if not m.isfile() or '..' in Path(m.name).parts or not m.name.startswith('borsh-1.8.1/'):continue
   path=d/m.name;path.parent.mkdir(exist_ok=True,parents=True);path.write_bytes(t.extractfile(m).read())
 lib=d/'libborsh.rlib';exe=d/'reference'
 subprocess.run([a.rustc,'--crate-name','borsh','--crate-type','rlib','--edition=2021','--cfg','feature="std"','--cfg','hash_collections',str(d/'borsh-1.8.1/src/lib.rs'),'-o',str(lib)],check=True)
 subprocess.run([a.rustc,'--edition=2021','--extern','borsh='+str(lib),str(H/'oracle.rs'),'-o',str(exe)],check=True)
 result=subprocess.check_output([str(exe)]).decode()
 assert result==(H/'rust-output.txt').read_text()
 # Use the compiled Rust conversion output to build canonical P2P wire via official protobuf schema.
 schema=a.upstream/'protocol/p2p/proto'
 def quote(hexstr):return '"'+''.join(chr(92)+'%03o'%n for n in bytes.fromhex(hexstr))+'"'
 pairs=[]
 for i,row in enumerate(result.splitlines()):
  tx,idx,amount,ver,script,daa,coinbase,cov,op,en=row.split('|')
  assert op==F['cases'][i]['wrpc_op'] and en==F['cases'][i]['wrpc_entry']
  pairs.append('outpointAndUtxoEntryPairs { outpoint { transactionId {bytes:'+quote(tx)+'} index:'+idx+'} utxoEntry { amount:'+amount+' scriptPublicKey { script:'+quote(script)+' version:'+ver+' } blockDaaScore:'+daa+' isCoinbase:'+coinbase+('' if cov=='-' else ' covenantId {bytes:'+quote(cov)+'}')+' } }')
 def packet(text):return subprocess.check_output([a.protoc,'-I'+str(schema),'--encode=protowire.KaspadMessage','messages.proto'],input=text.encode()).hex()
 def chunk(rows):return packet('pruningPointUtxoSetChunk { '+' '.join(rows)+' }')
 for i,one in enumerate(pairs):assert chunk([one])==F['frames'][f'row{i}']
 assert chunk(pairs)==F['frames']['combined'] and chunk([])==F['frames']['empty']
 assert chunk(pairs[::-1])==F['frames']['reverse'] and chunk([pairs[0],pairs[0]])==F['frames']['duplicate']
 assert chunk([pairs[0]]*1001)==F['frames']['too_many']
 print('PASS pinned original conversion + actual Borsh: 5 rows, 10 original binary model payloads, 10 independently encoded official protobuf chunk controls')
