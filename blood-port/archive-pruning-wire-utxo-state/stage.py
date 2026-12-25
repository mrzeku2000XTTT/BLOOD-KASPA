"""Reuse exact archive proof wire stage and append only original read-only
UTXO stream observer suffix. No import/storage package code staged."""
from pathlib import Path
import sys,subprocess,hashlib,re,shutil
H=Path(__file__).resolve().parent;P=H.parent;d=Path(sys.argv[1]);engine=sys.argv[2];prior=P/'archive-pruning-wire-history'
subprocess.run([sys.executable,str(prior/'stage.py'),str(d),engine],check=True)
# Prior adapter fixture only needed for native test. Keep production proof
# candidate bridge source unchanged.
f=d/'adapter/fixture_support_tests.blood'
if engine=='native':
 text=f.read_text().replace('kaspa.archive_pruning_wire_history','kaspa.archive_pruning_wire_utxo')
 (d/'utxobridge/history_fixture_tests.blood').write_text(text)
f.unlink()
raw=(P/'peer-pruning-wire-sync/core/wire.blood').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='59bab72c94077cc5b4f715946320df5571f41d40a03f0adff70fa8695a06eecc'
s=raw.decode();start=s.index('// Snapshot stream of actual protobuf UTXO rows.')
end='pub fn utxo_import_allowed(r:UtxoReview)->bool{false}'
suffix=s[start:s.index(end)+len(end)]+'\n'
f=d/'observer/archive.blood';f.write_text(f.read_text()+suffix)
f=d/'observer/package.blood';t=f.read_text();assert 'deps:['in t
f.write_text(t.replace('deps:[','deps:[Dep{name:"kaspa_pruning_utxo_chunk"},Dep{name:"kaspa_utxo_key_codec"},Dep{name:"kaspa_utxo_state"},Dep{name:"kaspa_utxo_commitment"},',1))
src=(P/'pruning-utxo-import/chunk.blood').read_bytes()
assert hashlib.sha256(src).hexdigest()=='dcd77de5c8523bda2d0945d40362af1bd82971eb20a771643adba62dbe66d64c'
(d/'utxochunk/chunk.blood').write_bytes(src)
(d/'utxochunk/package.blood').write_text('Package{name:"kaspa_pruning_utxo_chunk",src:".",caps:[],deps:[Dep{name:"kaspa_utxo_state"}]}\n')
raw=(H/'utxo-fixture.blood.source').read_text()
if True:
 # One exact actual original row submessage, extracted from complete
 # independently encoded chunk, not synthetic money/consensus authority.
 frame=bytes.fromhex(re.search(r'fn data_frame\(\).*?unhex\(b"([0-9a-f]+)"\)',raw).group(1))
 def var(b,p):
  v=0
  for i in range(10):
   x=b[p];p+=1;v|=(x&127)<<(7*i)
   if x<128:return v,p
  raise ValueError
 def enc(x):
  o=bytearray()
  while x>=128:o.append((x&127)|128);x>>=7
  return bytes(o)+bytes([x])
 k,p=var(frame,0);assert k==25*8+2
 ln,p=var(frame,p);body=frame[p:p+ln]
 k,p=var(body,0);assert k==10
 ln,p=var(body,p);pair=body[:p+ln]
 small=enc(25*8+2)+enc(len(pair))+pair
 text=raw if engine=='native' else 'namespace kaspa.archive_pruning_wire_utxo\n'+next(x for x in raw.splitlines()if x.startswith('fn done_frame'))+'\n'
 (d/'utxobridge/utxo_fixture_tests.blood').write_text(text+'fn small_frame()->Vec<u8>{unhex(b"'+small.hex()+'")}\n')
