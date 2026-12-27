// Test-only original type serialization. Not a DB accessor, no peer/processor.
fn bytes(s: &str) -> Vec<u8> {
    s.as_bytes().chunks_exact(2).map(|x| u8::from_str_radix(std::str::from_utf8(x).unwrap(),16).unwrap()).collect()
}
fn hex(v: &[u8]) -> String { v.iter().map(|x|format!("{x:02x}")).collect() }
fn h(s: &str) -> Hash { Hash::from_bytes(bytes(s).try_into().unwrap()) }
fn depth(m:Hash,f:Hash)->BlockDepthInfo { BlockDepthInfo{merge_depth_root:m,finality_point:f} }
fn set(a:&[Hash])->Arc<BlockHashSet>{
    let mut s=BlockHashSet::default();
    for &v in a { assert!(s.insert(v)); }
    Arc::new(s)
}
fn actual_set(name:&str,s:Arc<BlockHashSet>)->usize {
    // Exact upstream CachedDbAccess::write serialization expression.
    let raw=bincode::serialize(&s).unwrap();
    let back:Arc<BlockHashSet>=strict(&raw).unwrap();
    assert_eq!(*back,*s);
    let back_default:Arc<BlockHashSet>=bincode::deserialize(&raw).unwrap();assert_eq!(*back_default,*s);
    assert_eq!(raw.len(),8+32*s.len());
    for i in 0..raw.len(){assert!(strict::<Arc<BlockHashSet>>(&raw[..i]).is_err());}
    let mut plus=raw.clone();plus.push(0);
    assert!(strict::<Arc<BlockHashSet>>(&plus).is_err());
    assert_eq!(*bincode::deserialize::<Arc<BlockHashSet>>(&plus).unwrap(),*s);
    println!("SET_{name}={}",hex(&raw));raw.len()
}
fn actual_depth(name:&str,s:BlockDepthInfo)->usize {
    let raw=bincode::serialize(&s).unwrap();assert_eq!(raw.len(),64);
    let back:BlockDepthInfo=strict(&raw).unwrap();assert_eq!(back.merge_depth_root,s.merge_depth_root);assert_eq!(back.finality_point,s.finality_point);
    let d:BlockDepthInfo=bincode::deserialize(&raw).unwrap();assert_eq!(d.merge_depth_root,s.merge_depth_root);assert_eq!(d.finality_point,s.finality_point);
    assert_eq!(bincode::serialize(&back).unwrap(),raw);
    for i in 0..raw.len(){assert!(strict::<BlockDepthInfo>(&raw[..i]).is_err());}
    let mut plus=raw.clone();plus.push(0);assert!(strict::<BlockDepthInfo>(&plus).is_err());
    let d:BlockDepthInfo=bincode::deserialize(&plus).unwrap();
    assert_eq!(d.merge_depth_root,s.merge_depth_root);assert_eq!(d.finality_point,s.finality_point);
    println!("DEPTH_{name}={}",hex(&raw));raw.len()
}
fn main() {
    let [a,b,c]=PARENTS.map(h);
    let [reference_merge,reference_final]=DECLARED_DEPTH_ROOTS.map(h);
    let point=h(PROCESSING_POINT);
    assert_ne!(ORIGIN,NONE);assert_ne!(ORIGIN,point);
    assert_ne!(reference_merge,ORIGIN);assert_ne!(reference_final,ORIGIN);
    println!("ROW211={ROW211}");
    println!("PROCESSING_POINT={PROCESSING_POINT}");
    println!("DECLARED_POINT={DECLARED_POINT}");
    println!("ORIGIN={}",hex(&ORIGIN.0));println!("NONE={}",hex(&NONE.0));
    // Exact row211 archived non-DAA set is empty by the earlier sealed semantic result.
    // Singleton and all six orderings are synthetic controls using genuine IDs.
    let mut sp=actual_set("EMPTY",set(&[]));sp+=actual_set("SINGLE",set(&[a]));
    for (i,order) in [[a,b,c],[a,c,b],[b,a,c],[b,c,a],[c,a,b],[c,b,a]].iter().enumerate(){
        sp+=actual_set(&format!("PERM_{i}"),set(order));
    }
    // Hashbrown actual Deserialize accepts duplicate sequence entries and
    // collapses them. It is not an admission or strict logical set validator.
    let dup=bincode::serialize(&vec![a,a]).unwrap();
    let d:Arc<BlockHashSet>=strict(&dup).unwrap();assert_eq!(d.len(),1);assert!(d.contains(&a));
    println!("DUP_SEQUENCE={}",hex(&dup));
    println!("DUP_DECODE_LEN={}",d.len());
    // Original source's visitor reserve caps at 4096. Here the input is
    // bounded; no long loop can complete without data. EOF must fail.
    let huge=u64::MAX.to_le_bytes();
    assert!(strict::<Arc<BlockHashSet>>(&huge).is_err());
    println!("HUGE_COUNT_REFUSE=1");
    let dp=actual_depth("MODELED_ORIGIN",depth(ORIGIN,ORIGIN))+
        actual_depth("NONE",depth(NONE,NONE))+
        actual_depth("DECLARED",depth(reference_merge,reference_final))+
        actual_depth("DECLARED_SINGLE",depth(ORIGIN,reference_final))+
        actual_depth("PROCESSING",depth(point,ORIGIN))+
        actual_depth("NUMERIC_SENTINEL",depth({
            let mut x=[0u8;32];x[..2].copy_from_slice(&3056u16.to_le_bytes());Hash::from_bytes(x)
        },ORIGIN));
    assert_eq!(sp,672);assert_eq!(dp,384);
    println!("SET_PREFIX_REFUSALS={sp}");println!("DEPTH_PREFIX_REFUSALS={dp}");
    println!("SET_TRAILING_STRICT_REFUSALS=8");println!("SET_TRAILING_DEFAULT_ACCEPTS=8");
    println!("DEPTH_TRAILING_STRICT_REFUSALS=6");println!("DEPTH_TRAILING_DEFAULT_ACCEPTS=6");
}
