
use borsh::BorshSerialize;
use std::io::{self,Write};
trait Serializer {fn serialize<W:Write>(&self,writer:&mut W)->io::Result<()>;}
#[derive(Debug,PartialEq,Eq,Clone,Copy)]struct Hash([u8;32]);
impl Hash{fn from_bytes(x:[u8;32])->Self{Self(x)} fn as_bytes(&self)->&[u8;32]{&self.0}}
impl BorshSerialize for Hash{fn serialize<W:Write>(&self,w:&mut W)->io::Result<()>{self.0.serialize(w)}}
type TransactionId=Hash;type RpcHash=Hash;type TransactionIndexType=u32;
#[derive(Debug,PartialEq,Eq,Clone)]struct ScriptPublicKey{version:u16,script:Vec<u8>}
impl ScriptPublicKey{fn from_vec(version:u16,script:Vec<u8>)->Self{Self{version,script}}fn version(&self)->u16{self.version}fn script(&self)->&[u8]{&self.script}}
#[derive(Debug,PartialEq,Eq,Clone)]struct TransactionOutpoint{transaction_id:TransactionId,index:u32}
impl TransactionOutpoint{fn new(transaction_id:TransactionId,index:u32)->Self{Self{transaction_id,index}}}
#[derive(Debug,PartialEq,Eq,Clone)]struct UtxoEntry{amount:u64,script_public_key:ScriptPublicKey,block_daa_score:u64,is_coinbase:bool,covenant_id:Option<Hash>}
impl UtxoEntry{fn new(amount:u64,script_public_key:ScriptPublicKey,block_daa_score:u64,is_coinbase:bool,covenant_id:Option<Hash>)->Self{Self{amount,script_public_key,block_daa_score,is_coinbase,covenant_id}}}
struct RpcUtxoEntry{amount:u64,script_public_key:ScriptPublicKey,block_daa_score:u64,is_coinbase:bool,covenant_id:Option<Hash>}
struct RpcTransactionOutpoint{transaction_id:TransactionId,index:u32}
mod protowire{
 #[derive(Debug,Clone,Default)]pub struct TransactionId{pub bytes:Vec<u8>}
 #[derive(Debug,Clone,Default)]pub struct Hash{pub bytes:Vec<u8>}
 #[derive(Debug,Clone,Default)]pub struct Outpoint{pub transaction_id:Option<TransactionId>,pub index:u32}
 #[derive(Debug,Clone,Default)]pub struct ScriptPublicKey{pub script:Vec<u8>,pub version:u32}
 #[derive(Debug,Clone,Default)]pub struct UtxoEntry{pub amount:u64,pub script_public_key:Option<ScriptPublicKey>,pub block_daa_score:u64,pub is_coinbase:bool,pub covenant_id:Option<Hash>}
 #[derive(Debug,Clone,Default)]pub struct OutpointAndUtxoEntryPair{pub outpoint:Option<Outpoint>,pub utxo_entry:Option<UtxoEntry>}
 #[derive(Debug,Clone,Default)]pub struct PruningPointUtxoSetChunkMessage{pub outpoint_and_utxo_entry_pairs:Vec<OutpointAndUtxoEntryPair>}
}
#[derive(Debug)]struct ConversionError;
impl From<std::array::TryFromSliceError> for ConversionError{fn from(_:std::array::TryFromSliceError)->Self{Self}}
impl From<std::num::TryFromIntError> for ConversionError{fn from(_:std::num::TryFromIntError)->Self{Self}}
trait TryIntoOptionEx<T>{fn try_into_ex(self)->Result<T,ConversionError>;}
impl<A,T> TryIntoOptionEx<T> for Option<A>where A:TryInto<T,Error=ConversionError>{fn try_into_ex(self)->Result<T,ConversionError>{self.ok_or(ConversionError)?.try_into()}}
fn hx(b:&[u8])->String{b.iter().map(|x|format!("{x:02x}")).collect()}

macro_rules! store {
    ($type:ty, $value:expr_2021, $writer:expr_2021) => {
        <$type as borsh::BorshSerialize>::serialize($value, $writer)
    };
}
impl BorshSerialize for ScriptPublicKey {
    fn serialize<W: borsh::io::Write>(&self, writer: &mut W) -> borsh::io::Result<()> {
        borsh::BorshSerialize::serialize(&self.version, writer)?;
        // Vectors and slices are all serialized internally the same way
        borsh::BorshSerialize::serialize(&self.script.as_slice(), writer)?;
        Ok(())
    }
}
impl Serializer for RpcUtxoEntry {
    fn serialize<W: std::io::Write>(&self, writer: &mut W) -> std::io::Result<()> {
        store!(u8, &2, writer)?;
        store!(u64, &self.amount, writer)?;
        store!(ScriptPublicKey, &self.script_public_key, writer)?;
        store!(u64, &self.block_daa_score, writer)?;
        store!(bool, &self.is_coinbase, writer)?;
        store!(Option<RpcHash>, &self.covenant_id, writer)?;

        Ok(())
    }
}
impl Serializer for RpcTransactionOutpoint {
    fn serialize<W: std::io::Write>(&self, writer: &mut W) -> std::io::Result<()> {
        store!(u8, &1, writer)?;
        store!(TransactionId, &self.transaction_id, writer)?;
        store!(TransactionIndexType, &self.index, writer)?;

        Ok(())
    }
}
impl From<Hash> for protowire::TransactionId {
    fn from(hash: Hash) -> Self {
        Self { bytes: Vec::from(hash.as_bytes()) }
    }
}
impl From<&TransactionOutpoint> for protowire::Outpoint {
    fn from(outpoint: &TransactionOutpoint) -> Self {
        Self { transaction_id: Some(outpoint.transaction_id.into()), index: outpoint.index }
    }
}
impl From<&ScriptPublicKey> for protowire::ScriptPublicKey {
    fn from(script_public_key: &ScriptPublicKey) -> Self {
        Self { script: script_public_key.script().to_vec(), version: script_public_key.version() as u32 }
    }
}
impl TryFrom<protowire::TransactionId> for TransactionId {
    type Error = ConversionError;

    fn try_from(value: protowire::TransactionId) -> Result<Self, Self::Error> {
        Ok(Self::from_bytes(value.bytes.as_slice().try_into()?))
    }
}
impl TryFrom<protowire::Outpoint> for TransactionOutpoint {
    type Error = ConversionError;

    fn try_from(item: protowire::Outpoint) -> Result<Self, Self::Error> {
        Ok(Self::new(item.transaction_id.try_into_ex()?, item.index))
    }
}
impl TryFrom<protowire::ScriptPublicKey> for ScriptPublicKey {
    type Error = ConversionError;

    fn try_from(value: protowire::ScriptPublicKey) -> Result<Self, Self::Error> {
        Ok(Self::from_vec(value.version.try_into()?, value.script))
    }
}
impl TryFrom<protowire::UtxoEntry> for UtxoEntry {
    type Error = ConversionError;

    fn try_from(value: protowire::UtxoEntry) -> Result<Self, Self::Error> {
        Ok(Self::new(
            value.amount,
            value.script_public_key.try_into_ex()?,
            value.block_daa_score,
            value.is_coinbase,
            value.covenant_id.map(|x| x.try_into()).transpose()?,
        ))
    }
}
impl TryFrom<protowire::OutpointAndUtxoEntryPair> for (TransactionOutpoint, UtxoEntry) {
    type Error = ConversionError;

    fn try_from(value: protowire::OutpointAndUtxoEntryPair) -> Result<Self, Self::Error> {
        Ok((value.outpoint.try_into_ex()?, value.utxo_entry.try_into_ex()?))
    }
}
impl From<&UtxoEntry> for protowire::UtxoEntry {
    fn from(entry: &UtxoEntry) -> Self {
        Self {
            amount: entry.amount,
            script_public_key: Some((&entry.script_public_key).into()),
            block_daa_score: entry.block_daa_score,
            is_coinbase: entry.is_coinbase,
            covenant_id: entry.covenant_id.map(|x| x.into()),
        }
    }
}
impl From<(&TransactionOutpoint, &UtxoEntry)> for protowire::OutpointAndUtxoEntryPair {
    fn from((outpoint, entry): (&TransactionOutpoint, &UtxoEntry)) -> Self {
        Self { outpoint: Some(outpoint.into()), utxo_entry: Some(entry.into()) }
    }
}
impl From<Hash> for protowire::Hash {
    fn from(hash: Hash) -> Self {
        Self { bytes: Vec::from(hash.as_bytes()) }
    }
}
impl TryFrom<protowire::Hash> for Hash {
    type Error = ConversionError;

    fn try_from(hash: protowire::Hash) -> Result<Self, Self::Error> {
        Ok(Self::from_bytes(hash.bytes.as_slice().try_into()?))
    }
}
impl TryFrom<protowire::PruningPointUtxoSetChunkMessage> for Vec<(TransactionOutpoint, UtxoEntry)> {
    type Error = ConversionError;

    fn try_from(msg: protowire::PruningPointUtxoSetChunkMessage) -> Result<Self, Self::Error> {
        msg.outpoint_and_utxo_entry_pairs.into_iter().map(|p| p.try_into()).collect()
    }
}
impl From<UtxoEntry> for RpcUtxoEntry {
    fn from(entry: UtxoEntry) -> Self {
        Self {
            amount: entry.amount,
            script_public_key: entry.script_public_key,
            block_daa_score: entry.block_daa_score,
            is_coinbase: entry.is_coinbase,
            covenant_id: entry.covenant_id,
        }
    }
}

fn main(){
 let rows=vec![(TransactionOutpoint::new(Hash([97;32]),0),UtxoEntry::new(0,ScriptPublicKey::from_vec(0,vec![]),0,false,None)),(TransactionOutpoint::new(Hash([98;32]),256),UtxoEntry::new(125,ScriptPublicKey::from_vec(0,vec![81]),123456,true,None)),(TransactionOutpoint::new(Hash([98;32]),1),UtxoEntry::new(18446744073709551615,ScriptPublicKey::from_vec(65535,vec![0, 127, 128, 255]),18446744073709551615,false,Some(Hash([0;32])))),(TransactionOutpoint::new(Hash([98;32]),65537),UtxoEntry::new(16384,ScriptPublicKey::from_vec(1,vec![170, 32, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 135]),128,true,Some(Hash([255;32])))),(TransactionOutpoint::new(Hash([98;32]),4294967295),UtxoEntry::new(42,ScriptPublicKey::from_vec(7,vec![0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]),1,false,None))];
 for (o,e) in rows {
  let pair=protowire::OutpointAndUtxoEntryPair::from((&o,&e));
  let (decoded_o,decoded_e)=Vec::<(TransactionOutpoint,UtxoEntry)>::try_from(protowire::PruningPointUtxoSetChunkMessage{outpoint_and_utxo_entry_pairs:vec![pair.clone()]}).unwrap().remove(0);
  assert_eq!((decoded_o,decoded_e),(o.clone(),e.clone()));
  let a=pair.outpoint.unwrap();let b=pair.utxo_entry.unwrap();let k=b.script_public_key.unwrap();
  let mut op=vec![];let mut en=vec![];
  Serializer::serialize(&RpcTransactionOutpoint{transaction_id:o.transaction_id,index:o.index},&mut op).unwrap();
  Serializer::serialize(&RpcUtxoEntry::from(e),&mut en).unwrap();
  println!("{}|{}|{}|{}|{}|{}|{}|{}|{}|{}",hx(&a.transaction_id.unwrap().bytes),a.index,b.amount,k.version,hx(&k.script),b.block_daa_score,b.is_coinbase,b.covenant_id.map(|h|hx(&h.bytes)).unwrap_or("-".to_owned()),hx(&op),hx(&en));
 }
}
