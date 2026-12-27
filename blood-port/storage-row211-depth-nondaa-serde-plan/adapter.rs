use serde::{Serialize,Deserialize};
use bincode::Options;
use std::{sync::Arc,hash::{Hash as CoreHash,Hasher as CoreHasher,Hasher,BuildHasher}};
pub type HashSet<T, S = std::hash::RandomState> = hashbrown::HashSet<T, S>;
#[derive(Clone,Copy,Default,Debug,Eq,PartialOrd,Ord)]
pub struct Hash([u8;32]);
impl AsRef<[u8;32]> for Hash{fn as_ref(&self)->&[u8;32]{&self.0}}
impl From<[u8;32]> for Hash{fn from(v:[u8;32])->Self{Self(v)}}
// Original as_chunks::<8>() is stabilized after the available compiler.
// Equivalent exact 8-byte chunks for this adapter only.
impl Hash{pub fn iter_le_u64(&self)->impl ExactSizeIterator<Item=u64>+'_ {self.0.chunks_exact(8).map(|v|u64::from_le_bytes(v.try_into().unwrap()))}}

impl CoreHash for Hash {
    #[inline(always)]
    fn hash<H: CoreHasher>(&self, state: &mut H) {
        self.iter_le_u64().for_each(|x| x.hash(state));
    }
}
impl PartialEq for Hash {
    #[inline(always)]
    fn eq(&self, other: &Self) -> bool {
        self.0 == other.0
    }
}
macro_rules! serde_impl_ser_fixed_bytes_ref {
    ($t: ty, $size: expr) => {
        impl serde::Serialize for $t {
            fn serialize<S>(&self, serializer: S) -> Result<S::Ok, S::Error>
            where
                S: serde::Serializer,
            {
                let len = core::convert::AsRef::<[u8; $size]>::as_ref(self).len();
                if serializer.is_human_readable() { return Err(serde::ser::Error::custom("binary-only adapter")); } else {
                    let mut t = serializer.serialize_tuple(len)?;
                    for v in core::convert::AsRef::<[u8; $size]>::as_ref(self) {
                        serde::ser::SerializeTuple::serialize_element(&mut t, v)?
                    }
                    serde::ser::SerializeTuple::end(t)
                }
            }
        }
    };
}
macro_rules! serde_impl_deser_fixed_bytes_ref {
    ($t: ty, $size: expr) => {
        impl<'de> serde::Deserialize<'de> for $t {
            fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
            where
                D: serde::Deserializer<'de>,
            {
                struct MyVisitor<'de> {
                    marker: core::marker::PhantomData<$t>,
                    lifetime: core::marker::PhantomData<&'de ()>,
                }
                impl<'de> serde::de::Visitor<'de> for MyVisitor<'de> {
                    type Value = $t;

                    fn expecting(&self, formatter: &mut core::fmt::Formatter) -> core::fmt::Result {
                        write!(formatter, "a byte array of size {} to ", $size)?;
                        write!(formatter, "{}", stringify!($t))
                    }
                    #[inline]
                    fn visit_str<E>(self, v: &str) -> Result<Self::Value, E>
                    where
                        E: serde::de::Error,
                    {
                        let v: [u8; $size] = v.as_bytes().try_into().map_err(serde::de::Error::custom)?;
                        Ok(Self::Value::from(v))
                    }
                    #[inline]
                    fn visit_borrowed_str<E>(self, v: &'de str) -> Result<Self::Value, E>
                    where
                        E: serde::de::Error,
                    {
                        let v: [u8; $size] = v.as_bytes().try_into().map_err(serde::de::Error::custom)?;
                        Ok(Self::Value::from(v))
                    }
                    #[inline]
                    fn visit_bytes<E>(self, v: &[u8]) -> Result<Self::Value, E>
                    where
                        E: serde::de::Error,
                    {
                        let v: [u8; $size] = v.try_into().map_err(serde::de::Error::custom)?;
                        Ok(Self::Value::from(v))
                    }
                    #[inline]
                    fn visit_borrowed_bytes<E>(self, v: &'de [u8]) -> Result<Self::Value, E>
                    where
                        E: serde::de::Error,
                    {
                        let v: [u8; $size] = v.try_into().map_err(serde::de::Error::custom)?;
                        Ok(Self::Value::from(v))
                    }

                    #[inline]
                    fn visit_newtype_struct<D>(self, deserializer: D) -> Result<Self::Value, D::Error>
                    where
                        D: serde::Deserializer<'de>,
                    {
                        <[u8; $size] as serde::Deserialize>::deserialize(deserializer).map(|v| Self::Value::from(v))
                    }
                    #[inline]
                    fn visit_seq<A>(self, mut seq: A) -> Result<Self::Value, A::Error>
                    where
                        A: serde::de::SeqAccess<'de>,
                    {
                        let Some(value): Option<[u8; $size]> = seq.next_element()? else {
                            return Err(serde::de::Error::invalid_length(0usize, &"tuple struct fixed array with 1 element"));
                        };
                        Ok(Self::Value::from(value))
                    }
                }
                if deserializer.is_human_readable() { return Err(serde::de::Error::custom("binary-only adapter")); } else {
                    deserializer.deserialize_newtype_struct(
                        stringify!($t),
                        MyVisitor { marker: Default::default(), lifetime: Default::default() },
                    )
                }
            }
        }
    };
}
serde_impl_ser_fixed_bytes_ref!(Hash,32);
serde_impl_deser_fixed_bytes_ref!(Hash,32);

pub const HASH_SIZE: usize = 32;
impl Hash{pub const fn from_bytes(bytes: [u8; HASH_SIZE]) -> Self {
        Hash(bytes)
    }}
#[derive(Default, Clone, Copy)]
pub struct BlockHasher(u64);
impl Hasher for BlockHasher {
    #[inline(always)]
    fn finish(&self) -> u64 {
        self.0
    }
    #[inline(always)]
    fn write_u64(&mut self, v: u64) {
        self.0 = v;
    }
    #[cold]
    fn write(&mut self, _: &[u8]) {
        unimplemented!("use write_u64")
    }
}
impl BuildHasher for BlockHasher {
    type Hasher = Self;

    #[inline(always)]
    fn build_hasher(&self) -> Self::Hasher {
        Self(0)
    }
}
pub type BlockHashSet = HashSet<Hash, BlockHasher>;
pub const NONE: Hash = Hash::from_bytes([0u8; HASH_SIZE]);
pub const ORIGIN: Hash = Hash::from_bytes([0xfe; HASH_SIZE]);
#[derive(Clone, Copy, Serialize, Deserialize)]
struct BlockDepthInfo {
    merge_depth_root: Hash,
    finality_point: Hash,
}
fn strict<T:serde::de::DeserializeOwned>(b:&[u8])->bincode::Result<T>{
 bincode::DefaultOptions::new().with_fixint_encoding().reject_trailing_bytes().with_limit(65536).deserialize(b)
}
const ROW211:&str="258e01573e2beab8c058595d0ca79cae7c39e84588b60995c30453b59d5f246e";
const PROCESSING_POINT:&str="7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860";
const DECLARED_POINT:&str="4cb48d0b2073b802360145a15ad1abdc01d89b5c2fe4722630ab9b5fe9dfc4f2";
const PARENTS:[&str;3]=["7e8da42b8fc06848695a2146822144978af24edc3cbdc18554e58d9c60afd860","012ddd0345e1fb6c319bca7bf85bba29b9f6f868d815ae559479f44df0ca3bde","175528a5d9281220f52f6562379cb71146130e5a9e1761100817ccf3ca7bb78b"];
const DECLARED_DEPTH_ROOTS:[&str;2]=["0c0a3727de6789f1ddfe430862082f81034d156c67e952187f697dfef3e7899b","6d26930e94e4726e711e5e2061bceaef73b48391409ef44c56abe84395510352"];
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
