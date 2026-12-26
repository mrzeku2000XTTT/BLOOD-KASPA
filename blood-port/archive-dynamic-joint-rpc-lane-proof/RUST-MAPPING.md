# Pinned original Rusty Kaspa KIP21 RPC parity

| Original Rust v2.3.0 source | Bounded Blood native counterpart |
|---|---|
| rpc/service/src/service.rs::get_seq_commit_lane_proof_call | Official 1118/1119 protobuf request/response; 32-byte block/lane key; exact canonical OwnedSmtProof and optional lane tip+score; payload/context digest, parent sequence, inactivity shortcut. |
| consensus/src/consensus/mod.rs::get_seq_commit_lane_proof | Validate block identity, exclude genesis, require active physical archived selected chain. Original method requires current pruning point; this lab separately exposes explicit authenticated-original historical proof floor206, not actual current pruning. Never claim current pruning or versioned SMT availability. |
| crypto/smt/src/tree.rs::SparseMerkleTree::prove, child_branch_key | Actual extracted original method compiled unchanged against independent semantic BTreeMap node/leaf store for 182 cases. Blood native proof generator performs exact canonical SLO traversal, little-endian depth bitmap, big-endian key bits, terminal Full/Collapsed/CollapsedOther, original sibling order, exact unused-tail bits set to1. |
| crypto/smt/src/proof.rs::OwnedSmtProof, verify | Exact original serialization/parsing/root verification compiled; independent original hash/domain golden checks. Blood uses earlier native proof_root verifier and explicitly checks canonical unused terminal bits and original nonempty sibling shape. |
| crypto/smt/src/store.rs::SmtStore, BranchKey | Original read-only lookup trait and branch-prefix logic compiled. Semantic store is an adapter; not production original RocksDB/versioned store. |
| consensus/seq-commit/src/hashing.rs, verify.rs, types.rs | Re-fold lanes root, original context+miner payload digest, parent sequence and strict inactivity-shortcut anchor to exact bound original header sequence. Prior verified native active-lane Branch and Receipt, retained from same original replay, no caller proof or new UTXO replay. |
| consensus/src/pipeline/virtual_processor/processor.rs::inactivity_shortcut_block_for_pov | Full original selected chain from actual sealed original rows; strict blue score cutoff F200, re-derived from known original parent chain and crosschecked retained native receipt. |
| rpc/grpc/core/proto/rpc.proto and messages.proto | Official exact bytes independently encoded/decoded with original schema. No normal current /protowire.RPC/MessageStream endpoint. |

Original Rust proof generator initializes zero bitmap and explicitly
sets all omitted terminal/deeper bits. Earlier valid archive P2P fixture
proofs may have ignored deeper bitmap bits zero; their mathematical
verification remains sound, but this new RPC emits exact canonical
original generator bytes with all ignored deeper bits set to1.
The compiled differential uses original prove and proof serialization
functions; known BLAKE3 single-chunk dependency adapter and upstream
domain golden checks from previous reference stage, no claim full
original node/RocksDB or current network behavior.
