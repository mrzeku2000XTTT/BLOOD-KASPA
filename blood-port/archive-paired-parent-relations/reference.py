#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,struct,subprocess,sys,re
H=Path(__file__).resolve().parent;R,F,OUT,RC=(Path(x).resolve()for x in sys.argv[1:5]);OUT.mkdir(mode=0o700)
for l in (H/'RUST-SHA256.txt').read_text().splitlines():
 z,n=l.split('  ');assert hashlib.sha256((R/n).read_bytes()).hexdigest()==z,n
assert subprocess.check_output(['git','-C',R,'rev-parse','HEAD'],text=True).strip()=='2607c4629fe3eddad4e957247c6955358fc96e04'
r=(R/'consensus/src/model/stores/relations.rs').read_text();p=(R/'consensus/src/pipeline/header_processor/processor.rs').read_text();reg=(R/'database/src/registry.rs').read_text();store=(R/'consensus/src/consensus/storage.rs').read_text()
assert 'relations_write.insert_batch(&mut batch, ctx.hash, ctx.known_direct_parents.clone()).unwrap()' in p and 'reachability_relations_write.insert_batch(&mut batch, ctx.hash, ctx.known_direct_parents).unwrap()' in p
assert 'DbRelationsStore::new(\n            db.clone(),\n            0,' in store and 'DatabaseStorePrefixes::ReachabilityRelations.as_ref()' in store
assert 'pub type BlockHashes = Arc<Vec<Hash>>;' in (R/'consensus/core/src/blockhash.rs').read_text()
assert 'pub const ORIGIN: Hash = Hash::from_bytes([0xfe; HASH_SIZE]);' in (R/'consensus/core/src/blockhash.rs').read_text()
assert 'ReachabilityRelations = 17' in reg and 'RelationsParents = 18' in reg and 'bincode::serialize(&data)?' in (R/'database/src/access.rs').read_text()
def block(text,tag,start=0):
 a=text.index(tag,start);b=text.index('{',a)+1;d=1
 while d:d+=(text[b]=='{')-(text[b]=='}');b+=1
 return text[a:b]
# Exact constructors and ordinary parent setter/getter plus header
# filtering routine. Std-only adapters record values/physical keys;
# actual RocksDB and serde/bincode unavailable.
start=r.index('impl DbRelationsStore {')
methods=[block(r,'pub fn new(',start),block(r,'pub fn with_prefix(',start),block(r,'fn set_parents(',r.index('impl RelationsStore for DbRelationsStore')),block(r,'fn get_parents(',r.index('impl RelationsStoreReader for DbRelationsStore'))]
collect=block(p,'fn collect_known_direct_parents(')
enum_impl=block(reg,'impl IntoIterator for DatabaseStorePrefixes')
src=(H/'reference.rs').read_text().replace('// EXTRACT_METHODS','impl DbRelationsStore{\n'+'\n'.join(methods)+'\n}').replace('// EXTRACT_COLLECT','impl HeaderProcessor{\n'+collect+'\n}').replace('// EXTRACT_ENUM',enum_impl)
(OUT/'ref.rs').write_text(src);subprocess.run([RC,'--edition=2024','-C','opt-level=1',OUT/'ref.rs','-o',OUT/'ref'],check=True)
data=json.loads((F/'OFFSET-RECEIPT.json').read_text());rows=data['records'];ids={x['id'] for x in rows};lines=[' '.join(x['id']for x in rows)]
expected=[];records=[]
for r in rows:
 ps=r['header']['parentsByLevel'];parents=ps[0]if ps else[]
 lines.append(' '.join([r['id'],*parents]))
 known=[x for x in parents if x in ids];filtered=known or ['fe'*32]
 ordinary='1200'+r['id'];reach='1112'+r['id'];value=(struct.pack('<Q',len(filtered))+b''.join(bytes.fromhex(x)for x in filtered)).hex()
 expected.append(' '.join([ordinary,reach,value]))
 records.append(dict(row=r['row'],id=r['id'],parents=parents,original_known_projection=filtered,complete=bool(parents)and len(known)==len(parents)and len(set(parents))==len(parents),ordinary_key=ordinary,reachability_key=reach,source_derived_value=value))
out=subprocess.check_output([OUT/'ref'],input='\n'.join(lines)+'\n',text=True).splitlines();assert out==expected,(out,expected)
assert [x['row']for x in records if x['complete']]==[603,604,605,606,607]
print(json.dumps(dict(sourceSha=data['sourceSha'],original_methods_executed=True,serde_bincode_executed=False,records=records),sort_keys=True,indent=2))
