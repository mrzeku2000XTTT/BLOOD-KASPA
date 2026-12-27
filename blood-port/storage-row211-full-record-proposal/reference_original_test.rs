// FUTURE test in a NEW private original Kaspa v2.3.0 checkout,
// consensus/tests/header211_layout.rs. Not compiled or executed here.
// Uses original HeaderWithBlockLevel and GhostdagData, not an adapter.
use kaspa_consensus::model::stores::{headers::{HeaderWithBlockLevel,CompactHeaderData},ghostdag::{GhostdagData,CompactGhostdagData}};
use kaspa_consensus_core::{blockhash::BlockHashes,header::{Header,CompressedParents},BlueWorkType,BlockHashMap,HashKTypeMap,KType};
use kaspa_hashes::Hash;
use serde_json::Value;
use std::{sync::Arc,fs,env};
fn val(name:&str)->Value{serde_json::from_str(&fs::read_to_string(env::var(name).unwrap()).unwrap()).unwrap()}
fn hash(v:&Value)->Hash{v.as_str().unwrap().parse().unwrap()}
fn bytes(v:&Value)->Vec<u8>{v.as_str().unwrap().as_bytes().chunks_exact(2).map(|x|u8::from_str_radix(std::str::from_utf8(x).unwrap(),16).unwrap()).collect()}
fn ids(v:&Value)->Vec<Hash>{v.as_array().unwrap().iter().map(hash).collect()}
fn n(v:&Value)->u64{v.as_u64().unwrap()}
fn hex(v:&[u8])->String{v.iter().map(|b|format!("{b:02x}")).collect()}
fn output_vec(out:&mut Vec<u8>,v:&[Hash]){out.extend((v.len()as u64).to_le_bytes());for h in v{out.extend(h.as_bytes())}}
#[test]
fn exact_archived_header_full_and_normalized_gd(){
 let p=val("ROW211_EXPECTED_LAYOUT");let g=val("ROW211_EXPECTED_GD");
 let work=BlueWorkType::from_be_bytes(bytes(&g["work_be"]).try_into().unwrap());
 let roots=ids(&p["header_roots"]);
 let levels:Vec<Vec<Hash>>=g["expanded_parents"].as_array().unwrap().iter().map(ids).collect();
 let parents=CompressedParents::try_from(levels.clone()).unwrap();
 assert_eq!(parents.raw().iter().map(|(i,_)|*i as u64).collect::<Vec<_>>(),p["parent_run_ends"].as_array().unwrap().iter().map(n).collect::<Vec<_>>());
 let hdr=Header::new_finalized(n(&p["version"]) as u16,parents,roots[0],roots[1],roots[2],
  // Timestamp and root IDs are fixed original historical values, not fabricated current state.
  n(&p["timestamp"]),n(&g["bits"])as u32,n(&p["nonce"]),n(&g["daa"]),work,n(&g["score"]),hash(&g["declared_pruning"]));
 assert_eq!(hdr.hash,hash(&g["id"]));
 let (level,passed)=kaspa_pow::calc_block_level_check_pow(&hdr,254);
 assert_eq!((level,passed),(0,false));
 let full=HeaderWithBlockLevel{header:Arc::new(hdr),block_level:level};
 let header_bytes=bincode::serialize(&full).unwrap();assert_eq!(header_bytes.len(),n(&p["predicted_header_layout_length"])as usize);
 let back:HeaderWithBlockLevel=bincode::deserialize(&header_bytes).unwrap();
 assert_eq!(back.header.hash,full.header.hash);assert_eq!(back.block_level,level);
 assert_eq!(Vec::<Vec<Hash>>::from(&back.header.parents_by_level),levels);
 println!("HEADER={}",hex(&header_bytes));
 let compact:CompactHeaderData=(&*full.header).into();println!("COMPACT_HEADER={}",hex(&bincode::serialize(&compact).unwrap()));
 let sparse=g["sparse"].as_array().unwrap();let blues:BlockHashes=Arc::new(ids(&g["blues"]));let reds:BlockHashes=Arc::new(ids(&g["reds"]));
 // Test both insertion orders independently. No reliance on serde HashMap raw order.
 for reverse in [false,true] {
  let mut a:BlockHashMap<KType>=BlockHashMap::default();
  for i in 0..sparse.len(){let r=&sparse[if reverse{sparse.len()-1-i}else{i}];assert!(a.insert(hash(&r["id"]),n(&r["size"])as u16).is_none());}
  let sizes=HashKTypeMap::new(a.clone());
  let gd=GhostdagData::new(n(&g["score"]),work,hash(&g["selected"]),blues.clone(),reds.clone(),sizes);
  let raw=bincode::serialize(&gd).unwrap();let back:GhostdagData=bincode::deserialize(&raw).unwrap();
  assert_eq!(back.blue_score,gd.blue_score);assert_eq!(back.blue_work,gd.blue_work);assert_eq!(back.selected_parent,gd.selected_parent);
  assert_eq!(*back.mergeset_blues,*blues);assert_eq!(*back.mergeset_reds,*reds);assert_eq!(*back.blues_anticone_sizes,a);
  let c:CompactGhostdagData=(&back).into();let compact=bincode::serialize(&c).unwrap();
  println!("COMPACT_GD={}",hex(&compact));
  let mut norm=b"KBH211G1".to_vec();norm.extend(compact);output_vec(&mut norm,&back.mergeset_blues);output_vec(&mut norm,&back.mergeset_reds);
  let mut map:Vec<_>=back.blues_anticone_sizes.iter().map(|(k,v)|(k.as_bytes(),*v)).collect();map.sort_unstable_by_key(|x|x.0);
  norm.extend((map.len()as u64).to_le_bytes());for (h,k) in map{norm.extend(h);norm.extend(k.to_le_bytes())}
  println!("NORMALIZED_GD={}",hex(&norm));
 }
}
