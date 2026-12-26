// Adapter only: exact original Rust prove() implementation, standard
// proof serialization/verification and key prefix/branch helper extracted
// from pinned source. Independent materialized semantic node map. Not
// original live RocksDB, pruning lock or current consensus execution.
use proof::ProofTerminal;
#[derive(Default)]
struct ProofStore{
    leaves:BTreeMap<Hash,Hash>,
    nodes:BTreeMap<BranchKey,Node>,
}
impl SmtStore for ProofStore{
    type Error=std::convert::Infallible;
    fn get_node(&self,key:&BranchKey)->Result<Option<Node>,Self::Error>{Ok(self.nodes.get(key).copied())}
    fn get_leaf(&self,key:&Hash)->Result<Option<Hash>,Self::Error>{Ok(self.leaves.get(key).copied())}
}
struct ProofAdapter<H:SmtHasher,S:SmtStore>{store:S,_h:std::marker::PhantomData<H>}
include!("lane_tree_original.rs");

fn build_nodes(s:&mut ProofStore,xs:&[(Hash,Hash)],depth:usize)->Hash{
    if xs.is_empty(){return SeqCommitActiveNode::EMPTY_HASHES[256-depth]}
    if xs.len()==1{
        let(k,v)=xs[0];assert_ne!(v,ZERO_HASH);
        if depth<256{s.nodes.insert(BranchKey::new(depth as u8,&k),Node::Collapsed(CollapsedLeaf{lane_key:k,leaf_hash:v}));}
        return hash_node::<SeqCommitActiveCollapsedNode>(k,v)
    }
    assert!(depth<256);
    let(l,r):(Vec<_>,Vec<_>)=xs.iter().copied().partition(|(key,_)|!bit_at(key,depth));
    let root=hash_node::<SeqCommitActiveNode>(build_nodes(s,&l,depth+1),build_nodes(s,&r,depth+1));
    s.nodes.insert(BranchKey::new(depth as u8,&xs[0].0),Node::Internal(root));
    root
}
fn decode_hex(s:&str)->Hash{
    assert_eq!(s.len(),64);let mut raw=[0;32];
    for i in 0..32{raw[i]=u8::from_str_radix(&s[2*i..2*i+2],16).unwrap()}Hash::from_bytes(raw)
}
fn to_hex(bs:&[u8])->String{bs.iter().map(|b|format!("{b:02x}")).collect()}
fn main(){
    test_blake3_vectors();
    let args:Vec<_>=std::env::args().collect();
    let data=std::fs::read_to_string(&args[1]).unwrap();let mut tok=data.split_whitespace();
    let n:usize=tok.next().unwrap().parse().unwrap();let mut out=String::new();
    for _ in 0..n{
        let label=tok.next().unwrap();let count:usize=tok.next().unwrap().parse().unwrap();let mut pairs=Vec::new();let mut store=ProofStore::default();
        for _ in 0..count{let key=decode_hex(tok.next().unwrap());let value=decode_hex(tok.next().unwrap());assert!(store.leaves.insert(key,value).is_none());pairs.push((key,value));}
        let key=decode_hex(tok.next().unwrap());
        let root=build_nodes(&mut store,&pairs,0);
        let p=ProofAdapter::<SeqCommitActiveNode,_>{store,_h:std::marker::PhantomData};
        let proof=p.prove(&key).unwrap();
        let value=p.store.leaves.get(&key).copied();
        assert!(proof.verify::<SeqCommitActiveNode>(&key,value,root).unwrap());
        let bytes=proof.to_bytes();let parsed=OwnedSmtProof::from_bytes(&bytes).unwrap();assert_eq!(parsed,proof);
        out.push_str(&format!("{label} {root} {}\n",to_hex(&bytes)));
    }
    assert!(tok.next().is_none());std::fs::write(&args[2],out).unwrap();
    println!("Original Rust SparseMerkleTree::prove + OwnedSmtProof exact source: {n} vectors");
}
