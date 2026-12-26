"""Fetch only the pinned, public ISC Kaspa reference fixtures and verify SHA-256.
No local wallet data, write outside checkout, execution of downloaded content, or signing.
"""
from pathlib import Path
import hashlib,json,urllib.request
ROOT=Path(__file__).resolve().parents[2]
BASE="https://raw.githubusercontent.com/kaspanet/rusty-kaspa/2607c4629fe3eddad4e957247c6955358fc96e04/"
manifest=json.loads((Path(__file__).with_name("public-corpus-sha256.json")).read_text())
for name,want in manifest.items():
    p=ROOT/name
    if not any(p.resolve().is_relative_to(ROOT/sub) for sub in ("protocol/p2p/src/convert/model/trusted.rs", "mining/src/feerate/mod.rs", "mining/src/manager.rs", "protocol/flows/src/ibd/proof.rs", "protocol/flows/src/ibd/trusted_data.rs", "utils/src/binary_heap.rs", "utils/src/vec.rs", "testing/integration/testdata", "testing/integration/src/consensus_integration_tests.rs", "math/src/lib.rs", "math/src/uint.rs", "protocol/flows/src/flowcontext/transactions.rs", "utils/src/refs.rs", "consensus/src/model/services/reachability.rs", "wallet/bip32/src/xpublic_key.rs", "wallet/bip32/src/public_key.rs", "wallet/bip32/src/xkey.rs", "wallet/bip32/src/prefix.rs", "wallet/bip32/src/child_number.rs", "wallet/bip32/src/address_type.rs", "wallet/keys/src/derivation/gen1/hd.rs", "wallet/core/src/compat/gen1.rs", "wallet/core/src/tests/keys.rs", "consensus/smt-store/src/processor.rs", "protocol/p2p/src/convert/net_address.rs", "protocol/p2p/src/convert/messages.rs", "consensus/smt-store/src/keys.rs", "consensus/smt-store/src/reverse_blue_score.rs", "consensus/smt-store/src/score_index.rs", "database/src/registry.rs", "indexes/utxoindex/src/stores/supply.rs", "indexes/utxoindex/src/index.rs", "indexes/core/src/indexed_utxos.rs", "indexes/utxoindex/src/stores/script_public_keys.rs", "consensus/smt-store/src/streaming_import/mod.rs", "consensus/smt-store/src/lane_version_store.rs", "crypto/addresses/src/lib.rs", "rpc/core/src/error.rs", "protocol/p2p/src/common.rs", "protocol/flows/src/ibd/streams.rs", "protocol/flows/src/ibd/negotiate.rs", "protocol/flows/src/ibd/flow.rs", "mining/src/template_limits_tests.rs", "mining/src/block_template/policy.rs", "mining/src/block_template/builder.rs", "consensus/src/model/services/seq_commit_accessor.rs", "utils/src/serde_bytes_optional.rs", "utils/src/serde_bytes_fixed_ref/ser.rs", "crypto/hashes/src/lib.rs", "wallet/pskt/src/output.rs", "wallet/pskt/src/input.rs", "wallet/pskt/src/global.rs", "wallet/pskt/src/bundle.rs", "wallet/pskt/src/pskt.rs", "wallet/core/src/tx/mass.rs", "wallet/core/src/tx/generator/test.rs", "wallet/core/src/tx/generator/settings.rs", "wallet/core/src/tx/generator/generator.rs", "wallet/core/src/utxo/iterator.rs", "wallet/core/src/utils.rs", "wallet/core/src/utxo/balance.rs", "wallet/core/src/utxo/context.rs", "wallet/core/src/utxo/reference.rs", "wallet/core/src/utxo/settings.rs", "protocol/p2p/src/convert/tx.rs", "protocol/p2p/src/convert/header.rs", "utils/src/networking.rs", "protocol/flows/src/flow_context.rs", "core/src/time.rs", "mining/src/mempool", "crypto/txscript", "crypto/muhash", "crypto/hashes", "crypto/smt", "crypto/merkle", "protocol/p2p/proto", "protocol/flows/src/v10", "protocol/flows/src/service.rs", "protocol/p2p/src/core", "rpc/grpc/core/proto", "rpc/grpc/core/src/convert", "rpc/core/src/model", "rpc/core/src/convert", "rpc/core/src/api", "rpc/service/src", "cli", "kaspad/src", "rpc/grpc/client", "rpc/grpc/examples/simple_client", "consensus/core/src", "consensus/pow/src", "consensus/src/processes", "consensus/src/consensus", "consensus/src/model/stores", "consensus/src/pipeline/header_processor", "consensus/src/pipeline/body_processor", "consensus/seq-commit/src", "consensus/src/pipeline/virtual_processor")):
        raise RuntimeError("unsafe manifest path")
    if p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==want:
        print("verified",name); continue
    if p.exists():
        raise RuntimeError(f"Refusing to overwrite existing mismatched fixture {name}")
    with urllib.request.urlopen(BASE+name,timeout=30) as response:
        data=response.read(5_000_001)
    if len(data)>5_000_000 or hashlib.sha256(data).hexdigest()!=want:
        raise RuntimeError(f"fixture digest mismatch: {name}")
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("xb") as out: out.write(data)
    print("verified",name)
