"""Prepare checksum-pinned public Kaspa inputs without overwriting local files."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[2]
BASE = "https://raw.githubusercontent.com/kaspanet/rusty-kaspa/2607c4629fe3eddad4e957247c6955358fc96e04/"
MANIFEST = Path(__file__).with_name("public-corpus-sha256.json")
MAX_BYTES = 5_000_000
ALLOWED = (
    "cli",
    "components/addressmanager/src/lib.rs",
    "components/addressmanager/src/stores/address_store.rs",
    "components/addressmanager/src/stores/mod.rs",
    "consensus/core/src",
    "consensus/pow/src",
    "consensus/seq-commit/src",
    "consensus/smt-store/src/branch_version_store.rs",
    "consensus/smt-store/src/keys.rs",
    "consensus/smt-store/src/lane_version_store.rs",
    "consensus/smt-store/src/processor.rs",
    "consensus/smt-store/src/reverse_blue_score.rs",
    "consensus/smt-store/src/score_index.rs",
    "consensus/smt-store/src/streaming_import/db_sink.rs",
    "consensus/smt-store/src/streaming_import/mod.rs",
    "consensus/src/consensus",
    "consensus/src/model/services/reachability.rs",
    "consensus/src/model/services/seq_commit_accessor.rs",
    "consensus/src/model/stores",
    "consensus/src/model/stores/pruning_meta.rs",
    "consensus/src/pipeline/body_processor",
    "consensus/src/pipeline/deps_manager.rs",
    "consensus/src/pipeline/header_processor",
    "consensus/src/pipeline/pruning_processor/processor.rs",
    "consensus/src/pipeline/virtual_processor",
    "consensus/src/processes",
    "core/src/time.rs",
    "crypto/addresses/src/lib.rs",
    "crypto/hashes",
    "crypto/hashes/src/lib.rs",
    "crypto/merkle",
    "crypto/muhash",
    "crypto/smt",
    "crypto/txscript",
    "database/src/access.rs",
    "database/src/cache.rs",
    "database/src/db/rocksdb_preset.rs",
    "database/src/item.rs",
    "database/src/key.rs",
    "database/src/registry.rs",
    "database/src/writer.rs",
    "indexes/core/src/indexed_utxos.rs",
    "indexes/utxoindex/src/index.rs",
    "indexes/utxoindex/src/stores/script_public_keys.rs",
    "indexes/utxoindex/src/stores/supply.rs",
    "kaspad/src",
    "math/src/lib.rs",
    "math/src/uint.rs",
    "mining/src/block_template/builder.rs",
    "mining/src/block_template/policy.rs",
    "mining/src/feerate/mod.rs",
    "mining/src/manager.rs",
    "mining/src/mempool",
    "mining/src/model/topological_sort.rs",
    "mining/src/template_limits_tests.rs",
    "notify/src/address/tracker.rs",
    "protocol/flows/src/flow_context.rs",
    "protocol/flows/src/flowcontext/transactions.rs",
    "protocol/flows/src/ibd/flow.rs",
    "protocol/flows/src/ibd/negotiate.rs",
    "protocol/flows/src/ibd/proof.rs",
    "protocol/flows/src/ibd/streams.rs",
    "protocol/flows/src/ibd/trusted_data.rs",
    "protocol/flows/src/service.rs",
    "protocol/flows/src/v10",
    "protocol/flows/src/v11/mod.rs",
    "protocol/p2p/proto",
    "protocol/p2p/src/common.rs",
    "protocol/p2p/src/convert/hash.rs",
    "protocol/p2p/src/convert/header.rs",
    "protocol/p2p/src/convert/messages.rs",
    "protocol/p2p/src/convert/model/trusted.rs",
    "protocol/p2p/src/convert/net_address.rs",
    "protocol/p2p/src/convert/option.rs",
    "protocol/p2p/src/convert/tx.rs",
    "protocol/p2p/src/core",
    "rpc/core/src/api",
    "rpc/core/src/convert",
    "rpc/core/src/error.rs",
    "rpc/core/src/model",
    "rpc/grpc/client",
    "rpc/grpc/core/proto",
    "rpc/grpc/core/src/convert",
    "rpc/grpc/examples/simple_client",
    "rpc/service/src",
    "rpc/wrpc/server/src/address.rs",
    "testing/integration/src/consensus_integration_tests.rs",
    "testing/integration/testdata",
    "utils/src/binary_heap.rs",
    "utils/src/iter.rs",
    "utils/src/mem_size.rs",
    "utils/src/networking.rs",
    "utils/src/refs.rs",
    "utils/src/serde_bytes_fixed_ref/ser.rs",
    "utils/src/serde_bytes_optional.rs",
    "utils/src/vec.rs",
    "wallet/bip32/src/address_type.rs",
    "wallet/bip32/src/child_number.rs",
    "wallet/bip32/src/prefix.rs",
    "wallet/bip32/src/public_key.rs",
    "wallet/bip32/src/xkey.rs",
    "wallet/bip32/src/xpublic_key.rs",
    "wallet/core/src/compat/gen1.rs",
    "wallet/core/src/tests/keys.rs",
    "wallet/core/src/tx/generator/generator.rs",
    "wallet/core/src/tx/generator/settings.rs",
    "wallet/core/src/tx/generator/test.rs",
    "wallet/core/src/tx/mass.rs",
    "wallet/core/src/utils.rs",
    "wallet/core/src/utxo/balance.rs",
    "wallet/core/src/utxo/context.rs",
    "wallet/core/src/utxo/iterator.rs",
    "wallet/core/src/utxo/reference.rs",
    "wallet/core/src/utxo/settings.rs",
    "wallet/keys/src/derivation/gen1/hd.rs",
    "wallet/pskt/src/bundle.rs",
    "wallet/pskt/src/global.rs",
    "wallet/pskt/src/input.rs",
    "wallet/pskt/src/output.rs",
    "wallet/pskt/src/pskt.rs",
)
# The frozen populated RPC stage and its dependent packages pin this legacy
# path. Restore the public codec from the shared core, never from a wallet.
CODEC = "blood-port/core-workspace/address/address.blood"
LEGACY_CODEC = "blood-port/wallet/address.blood"
CODEC_SHA256 = "5220f39990d86a9534267469d9153c96c230b58088f790c5b3f219c9875be8d9"


def local_path(root, name):
    path = root / name
    if not path.is_relative_to(root) or path.resolve() != path:
        raise ValueError(f"Unsafe fixture path: {name}")
    return path


def install(name, expected, source_file):
    target = local_path(ROOT, name)
    if target.exists():
        if (not target.is_file() or target.stat().st_size > MAX_BYTES
                or hashlib.sha256(target.read_bytes()).hexdigest() != expected):
            raise RuntimeError(f"Refusing to overwrite existing mismatched fixture {name}")
    else:
        if source_file is None:
            stream = urlopen(BASE + name, timeout=30)
        else:
            stream = source_file.open("rb")
        with stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES or hashlib.sha256(data).hexdigest() != expected:
            raise RuntimeError(f"Fixture digest mismatch: {name}")
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as out:
            out.write(data)
    print("verified", name)


def prepare(source=None):
    """Use the pinned public URLs unless a local reference directory is given."""
    manifest = json.loads(MANIFEST.read_bytes())
    for name in manifest:
        if not any(Path(name).is_relative_to(path) for path in ALLOWED):
            raise ValueError(f"Unexpected manifest path: {name}")
        local_path(ROOT, name)
    for name, expected in manifest.items():
        install(name, expected, local_path(source, name) if source else None)
    install(LEGACY_CODEC, CODEC_SHA256, local_path(ROOT, CODEC))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path,
                        help="Read a local Rusty Kaspa v2.3.0 checkout without network access")
    args = parser.parse_args()
    prepare(args.reference.resolve(strict=True) if args.reference else None)


if __name__ == "__main__":
    main()
