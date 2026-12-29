#!/usr/bin/env python3
"""BK-GROK-024-R1 review-only selection. Does not stage, unpack, or search.

Each of the 73 ledger rows has one designated kind. file and prospective rows
must be that exact regular file. The bundle package row is the known literal.
The generated seed row has no output file; its only input path is checked and
then refused. No recursive name search and no symlink follow.
"""
from pathlib import Path
import hashlib, os, stat, sys
VERSION = "BK-GROK-024-R1"
FROZEN_R2 = "fb69b9decab53c26190acd6d3222339047027ce5"
SEED_INPUT_SHA256 = "fb287a23c881ee032f3555dad0891ae82562e836c3d09e1f835a02177d38da68"
OLD_WORKSPACE = "7ef71e75b178ff8a8975d7e3e475adebc639614d73b47879845a5bed302be101"
BUNDLE_LITERAL = """Package {name:\"kaspa_tn10_header_bundle_context\",src:\".\",caps:[],deps:[Dep{name:\"kaspa_header_parser\"}]}\n"""
POSITIVE_OPEN_PROMOTION_TEST = None
HOLD_REASON = "readiness HOLD; generated seed has no designated regular file and no session is proposed"
CHAIN = {
    "archive-mempool-preflight/stage.py": "f7f70039c34685e894c9539812425c7a5831530d876ef78470cd48b670b66f83",
    "archive-orphan-population-policy/stage.py": "e17b324d6ea49d8477cbb7f7c26e312715c83152477e01f3195d93973e736e21",
    "archive-orphan-promotion/stage.py": "4084c9137e0fe6f5e9ee69fd3bff12f963a0d1f2b2bd1976bccb9b56febe3e84",
    "archive-mempool-priority-sequence/stage.py": "44687b13e24abcf439646039cce8ed3a4e41f8cfbbbe1e8ded1f7b71587fb5fb",
    "tn10-mempool-readonly-rpc/stage_archive.py": "464ad7ef0af8fafd14fa6ec9331c19291bbc9a67f3a591261c5cabe7ebeed1cf",
}
# dest, kind, designated path relative to blood-port, ledger pin
ROWS = (
    ("availability/availability.blood", "file", "utxo-availability-evidence/availability.blood", "a2dadb9d23b5cb2ff008e9e87c683c4341915c6a38414af76f40a42d9f99d89e"),
    ("availability/package.blood", "file", "utxo-availability-evidence/package.blood", "73ebd761ebdb06b869003c59ca5342fd0ccdcdf6580c6f6b9fe9e52653006ee3"),
    ("blockbody/body_isolation.blood", "file", "block-body-validation/body_isolation.blood", "2fd647279aa5bd6a57407e3cc6036756b1b38d9885123fc9f10d2b80f18b22fc"),
    ("blockbody/package.blood", "file", "block-body-validation/package.blood", "f340098fd585b4461128c060c0b577dd16d68b1b788ba8ac9abd35b7e7d3a088"),
    ("body/package.blood", "file", "core-workspace/body/package.blood", "db0325a9c6a96f5db83d6f885649357a399ce860346898d7dbd47c918ee9fc98"),
    ("body/parse.blood", "file", "core-workspace/body/parse.blood", "89fdf2092b964dd90cbde4bc461f1ba27ad14a151fc15251747a09422c995f18"),
    ("bundle/bundle.blood", "file", "tn10-header-bundle-context/bundle.blood", "ad3934753260c364b39110e865909a82cde6914390e3bf393d538360e62b58cf"),
    ("bundle/candidate.blood", "file", "tn10-header-bundle-context/candidate.blood", "c4de89116781a3a9f791e33e92a85eaf3400331db9232ba26753b682104e1f2e"),
    ("bundle/check.blood", "file", "tn10-header-bundle-context/check.blood", "e59792478dd72798a48843d4fc8f629f6e0ee246a25a29cf1b05fa1ef948a9da"),
    ("bundle/daa.blood", "file", "tn10-header-bundle-context/daa.blood", "ef631a4a032213956136e4f5fe3170b844a26106f2e4d4775f6423098f626984"),
    ("bundle/isolation.blood", "file", "tn10-header-bundle-context/isolation.blood", "e385d97e0eed5bda7b1a154825b7886548045b7d5bc7caf72b929160e84e5f46"),
    ("bundle/package.blood", "literal", "", "7db99aea58e51fa49693f161876371c18cfe34cb9b8556b05bd089acfdf70f4a"),
    ("bundle/pow.blood", "file", "tn10-header-bundle-context/pow.blood", "ff96f5828e13cad3cb30b1cea2885b77dd4cfdee5545bdb64e713637539a4ed1"),
    ("bundle/target.blood", "file", "tn10-header-bundle-context/target.blood", "ce91d6971e207b63b5f5c91feda9f7270a96c8748bbd291ebbdc5a66b0c0205d"),
    ("bundle/tn10_isolation.blood", "file", "tn10-header-bundle-context/tn10_isolation.blood", "d982f5d09fc8fac566da62d232037745601735d0f77995b08729945af5331a63"),
    ("bundle/work.blood", "file", "tn10-header-bundle-context/work.blood", "5c418d94e7578945f7abe131e58c5fae0db32b6834169774c5f460a176998f29"),
    ("commitment/commitment.blood", "file", "utxo-commitment/commitment.blood", "03d0d55bdcdd2b746ff1ac81f9b2318c395434d9f229a3b415fb16a63525573b"),
    ("commitment/package.blood", "file", "utxo-commitment/package.blood", "4e2327d57c94bb6b8e30a7314d2132c2cfaa123d0e112bd0b10a0ee39aa57834"),
    ("context/contextual.blood", "file", "transaction-context-validation/contextual.blood", "bf176ccad53ae6c0f535389470949f7d6c5b2168c1bb9fd8719e45a0de87c27e"),
    ("context/package.blood", "file", "transaction-context-validation/package.blood", "f00fded3e4d8f948f5d6efb81405ea4955545d8f9018cde0d39dad69cbcaf5d8"),
    ("digest/hash_ops.blood", "file", "script-crypto/hash_ops.blood", "4dce9c87a1a36a14ce474825d01dda0ecf21a5972e35f3955fc52878cce91528"),
    ("digest/package.blood", "file", "script-crypto/package.blood", "6bb1d435dac6a0079dfedd6bd4a95128e08645744a2de261b6385c2a2c3b953f"),
    ("digest/sighash.blood", "file", "script-crypto/sighash.blood", "c73ec9ff2214c74d85cd1807809c7073068aa82b1e1612b30c4862d31ee57f92"),
    ("header/hash.blood", "file", "core-workspace/header/hash.blood", "9399adeca8f020d7f8c117e494e36a5cb1ad19fc316ddd022a94ff4e04aff059"),
    ("header/header.blood", "file", "core-workspace/header/header.blood", "da7fccc284e7e8cd74e39448808ec62fed2935608625af9d930805560a5ca6d5"),
    ("header/package.blood", "file", "core-workspace/header/package.blood", "ad2275d6de42aad79c9043b3eee362852bb22c4c237387bd60e33669fc7b7a01"),
    ("header/parse.blood", "file", "core-workspace/header/parse.blood", "d131aaf467e494075aa28356a3ebc5aaaa7b4f38eaf502a023cce27256a2a424"),
    ("indexed/archive_roster.blood", "file", "historical-indexed-state-replay/archive_roster.blood", "cd474775eb7d4a094e023a500f147cddbd664fe13017aab7a7b8f2a5006235a4"),
    ("indexed/index.blood", "file", "historical-indexed-state-replay/index.blood", "65448c17fbbc6afd142a00ac60ac8d6c5baf4d5ac527200e08353391962ae203"),
    ("indexed/package.blood", "file", "historical-indexed-state-replay/package.blood", "e6af5f285215bfee62908c72d9041e91910b72f5ee4e15df67200dbb66a944f1"),
    ("indexed/replay.blood", "file", "historical-indexed-state-replay/replay.blood", "ed157c98c19e2439a5c398e77596542dab94c2fc01f1adb23e1b7a572867c587"),
    ("isolation/package.blood", "file", "transaction-validation/package.blood", "455b92f014ee1de3ee7e53f7712a5721be80ed304a049667e62283c949b93875"),
    ("isolation/validation.blood", "file", "transaction-validation/validation.blood", "337a5972c0db5f5cf9f5355c513c21acdf57b7c53151a334a35e5ccab678ed1d"),
    ("leaf/bridge.blood", "prospective", "rpc-preflight-draft-adapter/bridge.blood", "390347f9f85f7ffd63e4d68cea39ccf3a814df3a091c447226044a8a3fcad64f"),
    ("leaf/package.blood", "prospective", "rpc-preflight-draft-adapter/package.blood", "a1a8ce25013484be08609668cb5ba7ee3407ed46ea60285f5eacea1a3df1367f"),
    ("mass/mass.blood", "file", "storage-mass/mass.blood", "e569d768de6e4e949e023025febd4bf5f46cdf902dc3c909532e8dceaf1664ee"),
    ("mass/package.blood", "file", "storage-mass/package.blood", "61bca831184a0ed702139379256e490024dadd704e8df3d59a35ec326b1ac015"),
    ("mempool/archived_seed_tests.blood", "generated", "mempool-validation/native-full-tests.blood.native", "eb163e4f7fa9df30fde524dd288ff2244684ee1cfe998d540934b9c4b560b992"),
    ("mempool/expiry.blood", "file", "archive-mempool-expiration/expiry.blood", "9ed1b7342a04bde27c7d5fb2a026ba5cc5785789ea90c7ae6ec5ba79d8cc0963"),
    ("mempool/mempool.blood", "file", "mempool-validation/mempool.blood", "1d6c8c96a7180632ae571c3158266c4b37159d461d9c71a35b3bf00167546d00"),
    ("mempool/package.blood", "file", "mempool-validation/package.blood", "9d51f073d85c806331a3a15ba12bcfab8db2df9766dd5dc6b240e6af48e8fcdb"),
    ("mempool/policy.blood", "file", "mempool-validation/policy.blood", "3a2ceee72d0ba859bb9cb9f764e6fcc3db3715a8cf75214935a5d1f6079414ae"),
    ("mempool/population.blood", "file", "archive-orphan-population-policy/population.blood", "c16ffac6e364bb3922b4e05605126f9eef745522f88002ec1cd4ba46fb907717"),
    ("mempool/population_tests.blood", "file", "archive-orphan-population-policy/population_tests.blood", "3969097ce187748101e383749eb5ca6c0f2bfa4ac5b34e58fc7d7976120066e4"),
    ("mempool/preflight.blood", "file", "archive-mempool-preflight/preflight.blood", "b345ced6ccf13e8c617b1953794665d68c1823613af6c9cd21ff8b9bf1fb427b"),
    ("mempool/preflight_tests.blood", "file", "archive-mempool-preflight/preflight_tests.blood", "fb99a3884e65d2a404a6dd728b9d78c0ab87ec6b9fc879a7d137384a8296605d"),
    ("mempool/priority.blood", "file", "archive-mempool-priority-sequence/priority.blood", "b5f0d1771fa5f59d4382cf1c46c8c0942fa55c717bb6d834af1d203497458201"),
    ("mempool/priority_tests.blood", "file", "archive-mempool-priority-sequence/priority_tests.blood", "fb7b5ce8cf14002fe30cb988ade4de2b5a05210c354a06ee561752f921a2b240"),
    ("mempool/promotion.blood", "file", "archive-orphan-promotion/promotion.blood", "152932c8e72ac0e05cb4a298af249b7265d88baa64b62020503f4d61c5b2a035"),
    ("mempool/promotion_tests.blood", "file", "archive-orphan-promotion/promotion_tests.blood", "931b781b968035465e0646882900cfd901e305148802ee203d0dda205b96e8fb"),
    ("mempool/rbf_review.blood", "file", "archive-rbf-policy/rbf_review.blood", "f33597c3cb8e633f48863c3a31696553747d0f59f7cbdb38d64b9fd19639ac8f"),
    ("merkle/branch.blood", "file", "core-workspace/merkle/branch.blood", "cfdc5ff91633b32eebb150d5c43536d8ad79bc6c3b83288c4e0c46d34cd10c07"),
    ("merkle/package.blood", "file", "core-workspace/merkle/package.blood", "a1a6abe5344bf9c5dab93e66876791551c10a808d8b48f722f5f17b43aa29d1d"),
    ("merkle/tree.blood", "file", "core-workspace/merkle/tree.blood", "8857bbca798605a735753af0ce13224ea5237e9dece78d000522b09130dab4db"),
    ("rpc/dependencies.blood", "file", "rpc-transaction-admission/dependencies.blood", "03548ac8b42f9f26ed12641a2ed94bd632ba7e2ed91cb4703ece740ef500a901"),
    ("rpc/package.blood", "file", "rpc-transaction-admission/package.blood", "817d449a081ef25f523214ae795d96eba97f66f0416b1444eb3687a6ccf6cab1"),
    ("rpc/rpc-tests.blood", "file", "rpc-transaction-admission/rpc-tests.blood", "caef2c1ac64cea646547ee9d9c5b2200bce7a32f44fb1c4f5a1c0e66625fb3e2"),
    ("rpc/rpc.blood", "file", "rpc-transaction-admission/rpc.blood", "c22d32154fe42f6f52af6963ad1e7424ee0450831952d6c6a3f673e9c20c4806"),
    ("script/package.blood", "file", "script-validation/package.blood", "3aa924e2236d5b3a74c51a3a9dd41c174b016b4a1912a88c8eea3ca891f59942"),
    ("script/script.blood", "file", "script-validation/script.blood", "f5bdfb1aae6b6a16531dcad51b9cbce6c6bbef233722b71347d92e66985a0783"),
    ("sigcontext/context.blood", "file", "script-signature-context/context.blood", "8a52a1488dd6d4218850014efd700194caacd257c4dffd42b33da941a8164e79"),
    ("sigcontext/package.blood", "file", "script-signature-context/package.blood", "98dd947e51f6eab9c9fbc81c8a9935339ffb0cfa2b1ccdaef95c70746f7a08a1"),
    ("txcodec/blake2.blood", "file", "core-workspace/txcodec/blake2.blood", "8410602c9f3401d1b5bdbb05fd92177b46df2374a781cfd78518da1bec1c81ee"),
    ("txcodec/blake3.blood", "file", "core-workspace/txcodec/blake3.blood", "df1419d4973226f1871053b86bb0c7113db039984d79668b0a0b32ef0b873942"),
    ("txcodec/package.blood", "file", "core-workspace/txcodec/package.blood", "33399b684ea92ff85329214feb40790fc9d1d77acfe607ba87a4c924a0e0b28c"),
    ("txcodec/tx.blood", "file", "core-workspace/txcodec/tx.blood", "ca8a7aa4a443f76ff08bab5716e802858a638eb0061a0638aaa9c31fc5bdfed6"),
    ("txevidence/evidence.blood", "file", "tn10-transaction-evidence/evidence.blood", "68e01ac374febcf623c6cf2dc5211f5577c87a098a636fe9177c3e30475bfc46"),
    ("txevidence/package.blood", "file", "tn10-transaction-evidence/package.blood", "b9793d9da79b250443455854a873913160b09ce4fb7dcec1d0d086facd88aa6d"),
    ("utxo/package.blood", "file", "utxo-state/package.blood", "c89a9b2ff5d36f1a37ab04cfcca9f97983d2176008403a88e09c38ce1a406a62"),
    ("utxo/state.blood", "file", "utxo-state/state.blood", "fd84db389df2f6af643c9ac4ad1d2b9618d5ddfe9dc3bfd2287b4d858b6edf58"),
    ("verification/package.blood", "file", "signature-verification/package.blood", "8dc235ab3ff2be17cebf9c5b0fc40020f9e0c9f49ac35e7867fd928a3e371154"),
    ("verification/verify.blood", "file", "signature-verification/verify.blood", "0269dcea485d26c4512999e88d417b65c8628f70bf4f895c78739249837fca38"),
    ("workspace.blood", "prospective", "rpc-preflight-draft-adapter/PROSPECTIVE-WORKSPACE.blood", "2b8bf8254ed556b5d6bc7bae12c22c1e6f8009e8eef9a00fcab7b7832c3fb901"),
)

def fail(message):
    raise SystemExit("BK-GROK-024-R1 fail closed: " + message)

def read_regular(path):
    if path.is_symlink():
        fail("symlink " + path.as_posix())
    try:
        info = path.lstat()
    except FileNotFoundError:
        fail("missing " + path.as_posix())
    if not stat.S_ISREG(info.st_mode):
        fail("not a regular file " + path.as_posix())
    fd = os.open(path, os.O_RDONLY)
    try:
        return os.read(fd, info.st_size + 1)
    finally:
        os.close(fd)

def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()

def parse(text):
    out = {}
    for line in text.splitlines():
        if line.strip():
            digest, name = line.split("  ", 1)
            if name in out:
                fail("duplicate ledger path " + name)
            out[name] = digest
    return out

def select(port):
    """Refuse readiness unless every designated row matches. Writes nothing."""
    port = Path(port)
    for rel, pin in CHAIN.items():
        if sha_bytes(read_regular(port / rel)) != pin:
            fail("stage source pin mismatch " + rel)
    prior = parse((port / "archive-mempool-preflight" / "STAGED-SHA256.txt").read_text(encoding="utf-8"))
    if len(prior) != 67 or prior.get("workspace.blood") != OLD_WORKSPACE:
        fail("prior 67 ledger mismatch")
    if len(ROWS) != 73:
        fail("row table is not 73")
    chosen = {}
    for dest, kind, src, pin in ROWS:
        if dest in chosen:
            fail("duplicate row " + dest)
        if kind == "literal":
            if sha_bytes(BUNDLE_LITERAL.encode()) != pin:
                fail("bundle literal pin mismatch")
            chosen[dest] = pin
            continue
        if kind == "generated":
            data = read_regular(port / src)
            if sha_bytes(data) != SEED_INPUT_SHA256:
                fail("generated seed input mismatch")
            fail("generated seed output has no designated regular file")
        if kind not in ("file", "prospective"):
            fail("unknown kind " + kind)
        if sha_bytes(read_regular(port / src)) != pin:
            fail("mismatched " + src)
        chosen[dest] = pin
        if kind == "file" and dest in prior and prior[dest] != pin:
            fail("prior ledger disagrees " + dest)
    if chosen.get("mempool/archived_seed_tests.blood") != prior.get("mempool/archived_seed_tests.blood"):
        fail("prior seed pin mismatch")
    if len(chosen) != 73:
        fail("selection is not 73 rows")
    return chosen

if __name__ == "__main__":
    print(HOLD_REASON)
    print("select() not run", VERSION)
    sys.exit(2)
