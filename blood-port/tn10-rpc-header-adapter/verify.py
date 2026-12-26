"""Independent RPC header codec and staged Blood runner.

Protobuf field numbers are the pinned RpcBlockHeader layout. blueWork text is
the official lowercase hex of the integer, with leading zeros removed. This
file does not import the Blood package and does not contact a network.
"""
import hashlib, json, os, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEADER = HERE.parent / "header-parser"
POINT_LOCK = "c40a62c0421c0824c37df28727144316a15b563adf5b716ce6828c56f7e55de5"
PARENT_LOCK = "e6e444b9e79842a9448b0004c42749503bf2f1e91fdd8a86ef52edf6a6793f99"
CONTROL_ID = "395c91a24e3c8257fc0486093d3e79df60ccb7d52d61857723fc24791b140687"
CORPUS_ID = "8fd74661768b785833da64364a6091a2415d3c925c97a544f0c88ee9e0a33860"
DROPPED_LOCK = "64ab13e939df05e824b2531afc464791962ca11bb813294689b0b2c214125dcb"
BRANCH = "grok/bk-grok-003-header-preflight:blood-port/tn10-public-header-projection/fixtures/"

def q(n):
    return int(n).to_bytes(8, "little")

def work_bytes(text):
    if len(text) % 2 == 1:
        text = "0" + text
    return bytes.fromhex(text).lstrip(b"\x00")

def to_rpc_hex(text):
    raw = work_bytes(text)
    if not raw:
        return "0"
    return raw.hex().lstrip("0")

def digest_of(header):
    levels = header["parents"]
    raw = int(header["version"]).to_bytes(2, "little") + q(len(levels))
    for level in levels:
        hashes = level["parentHashes"]
        raw += q(len(hashes)) + b"".join(bytes.fromhex(item) for item in hashes)
    for key in ("hashMerkleRoot", "acceptedIdMerkleRoot", "utxoCommitment"):
        raw += bytes.fromhex(header[key])
    raw += q(header["timestamp"]) + int(header["bits"]).to_bytes(4, "little")
    raw += q(header["nonce"]) + q(header["daaScore"]) + q(header["blueScore"])
    work = work_bytes(header["blueWork"])
    raw += q(len(work)) + work + bytes.fromhex(header["pruningPoint"])
    return hashlib.blake2b(raw, key=b"BlockHash", digest_size=32).hexdigest()

def varint(value):
    out = bytearray()
    number = int(value)
    while True:
        piece = number & 0x7F
        number >>= 7
        if number:
            out.append(piece | 0x80)
        else:
            out.append(piece)
            return bytes(out)

def tag(field, wire):
    return varint((field << 3) | wire)

def delimited(field, payload):
    return tag(field, 2) + varint(len(payload)) + payload

def proto_string(field, text):
    return delimited(field, text.encode("ascii"))

def encode_protobuf(header, claimed, include_hash=True):
    work = to_rpc_hex(header["blueWork"])
    parts = [
        tag(1, 0) + varint(header["version"]),
        proto_string(3, header["hashMerkleRoot"]),
        proto_string(4, header["acceptedIdMerkleRoot"]),
        proto_string(5, header["utxoCommitment"]),
        tag(6, 0) + varint(header["timestamp"]),
        tag(7, 0) + varint(header["bits"]),
        tag(8, 0) + varint(header["nonce"]),
        tag(9, 0) + varint(header["daaScore"]),
        proto_string(10, work),
    ]
    for level in header["parents"]:
        body = b"".join(proto_string(1, item) for item in level["parentHashes"])
        parts.append(delimited(12, body))
    parts.append(tag(13, 0) + varint(header["blueScore"]))
    parts.append(proto_string(14, header["pruningPoint"]))
    if include_hash:
        parts.append(proto_string(15, claimed))
    return b"".join(parts)

def read_varint(buf, index):
    value = 0
    shift = 0
    while shift <= 63:
        byte = buf[index]
        index += 1
        value |= (byte & 0x7F) << shift
        if byte < 128:
            return value, index
        shift += 7
    raise ValueError("varint")

def decode_level(buf):
    index = 0
    hashes = []
    while index < len(buf):
        key, index = read_varint(buf, index)
        field, wire = key >> 3, key & 7
        if field != 1 or wire != 2:
            raise ValueError("level shape")
        length, index = read_varint(buf, index)
        hashes.append(buf[index:index + length].decode("ascii"))
        index += length
    return hashes

def decode_protobuf(buf):
    index = 0
    numbers = {}
    strings = {}
    parents = []
    while index < len(buf):
        key, index = read_varint(buf, index)
        field, wire = key >> 3, key & 7
        if wire == 0:
            value, index = read_varint(buf, index)
            numbers[field] = value
        elif wire == 2:
            length, index = read_varint(buf, index)
            chunk = buf[index:index + length]
            index += length
            if field == 12:
                parents.append(decode_level(chunk))
            else:
                strings[field] = chunk.decode("ascii")
        else:
            raise ValueError("wire")
    return numbers, strings, parents

def public_json(header, claimed):
    ordered = {}
    for key, value in header.items():
        ordered[key] = value
    ordered["hash"] = claimed
    return json.dumps(ordered, separators=(",", ":"))

def spaced_json(header, claimed):
    ordered = {}
    for key, value in header.items():
        ordered[key] = value
    ordered["hash"] = claimed
    return json.dumps(ordered, separators=(", ", ": "))

def core_json(header, claimed):
    body = {
        "hash": claimed,
        "version": int(header["version"]),
        "parentsByLevel": [level["parentHashes"] for level in header["parents"]],
        "hashMerkleRoot": header["hashMerkleRoot"],
        "acceptedIdMerkleRoot": header["acceptedIdMerkleRoot"],
        "utxoCommitment": header["utxoCommitment"],
        "timestamp": str(int(header["timestamp"])),
        "bits": int(header["bits"]),
        "nonce": str(int(header["nonce"])),
        "daaScore": str(int(header["daaScore"])),
        "blueWork": to_rpc_hex(header["blueWork"]),
        "blueScore": str(int(header["blueScore"])),
        "pruningPoint": header["pruningPoint"],
    }
    return json.dumps(body, separators=(",", ":"))

def blood_quote(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'

def load_record(name):
    return json.loads((HERE / "fixtures" / name).read_bytes())

def direct_count(header):
    return len(header["parents"][0]["parentHashes"])

def p2p_bytes():
    # cumulativeLevel before the hash message, so the unknown field is seen first.
    hash_message = delimited(1, b"\x00" * 32)
    level = tag(2, 0) + varint(1) + delimited(1, hash_message)
    return delimited(12, level)

def p2p_ordered_bytes():
    # Official P2P field order: Hash message, then cumulativeLevel.
    hash_message = delimited(1, b"\x00" * 32)
    level = delimited(1, hash_message) + tag(2, 0) + varint(1)
    return delimited(12, level)

def init_fixtures():
    folder = HERE / "fixtures"
    folder.mkdir(exist_ok=True)
    mapping = {
        "control.json": "control-tip.json",
        "corpus.json": "corpus-header.json",
        "point.json": "point.json",
        "parent.json": "parent.json",
    }
    root = HERE.parents[1]
    for dest, source in mapping.items():
        raw = subprocess.check_output(["git", "show", BRANCH + source], cwd=root)
        body = json.loads(raw)
        record = {"hash": body["verboseData"]["hash"], "header": body["header"]}
        text = json.dumps(record, separators=(",", ":")) + "\n"
        (folder / dest).write_bytes(text.encode("ascii"))
        print("WROTE", dest, len(text))

def emit_tests():
    records = {name: load_record(name + ".json") for name in ("control", "corpus", "point", "parent")}
    dropped = json.loads(json.dumps(records["control"]["header"]))
    dropped["parents"] = dropped["parents"][:-1]
    upper = json.loads(json.dumps(records["point"]["header"]))
    merkle = upper["hashMerkleRoot"]
    upper["hashMerkleRoot"] = "A" + merkle[1:]
    stripped = json.loads(json.dumps(records["point"]["header"]))
    stripped["blueWork"] = to_rpc_hex(stripped["blueWork"])
    docs = {
        "control_proto": encode_protobuf(records["control"]["header"], records["control"]["hash"]).hex(),
        "control_json": public_json(records["control"]["header"], records["control"]["hash"]),
        "control_core": core_json(records["control"]["header"], records["control"]["hash"]),
        "corpus_proto": encode_protobuf(records["corpus"]["header"], records["corpus"]["hash"]).hex(),
        "corpus_json": public_json(records["corpus"]["header"], records["corpus"]["hash"]),
        "point_proto": encode_protobuf(records["point"]["header"], records["point"]["hash"]).hex(),
        "point_json": public_json(records["point"]["header"], records["point"]["hash"]),
        "point_spaced": spaced_json(records["point"]["header"], records["point"]["hash"]),
        "point_work": public_json(stripped, records["point"]["hash"]),
        "parent_proto": encode_protobuf(records["parent"]["header"], records["parent"]["hash"]).hex(),
        "parent_json": public_json(records["parent"]["header"], records["parent"]["hash"]),
        "dropped_proto": encode_protobuf(dropped, records["control"]["hash"]).hex(),
        "upper_proto": encode_protobuf(upper, records["point"]["hash"]).hex(),
        "missing_proto": encode_protobuf(records["point"]["header"], records["point"]["hash"], include_hash=False).hex(),
        "p2p_proto": p2p_bytes().hex(),
        "p2p_ordered": p2p_ordered_bytes().hex(),
    }
    lines = [
        "namespace kaspa.rpc_header_adapter",
        "",
        "fn eq(a:[u8],b:[u8])->bool{if a.len()!=b.len(){return false};for i in 0..a.len(){if a[i]!=b[i]{return false}};true}",
        "fn unhex(s:str)->Vec<u8>{let out:Vec<u8>=[];let n=s.len()/2;for i in 0..n{let a=s.byte(2*i);let c=s.byte(2*i+1);let h=if a>=48&&a<=57{a-48}else{a-87};let l=if c>=48&&c<=57{c-48}else{c-87};out.push(h*16+l)};move out}",
        "",
    ]
    for name, text in docs.items():
        lines.append("fn %s()->str{%s}" % (name, blood_quote(text)))
        lines.append("")
    def expect(title, call, kind, levels, direct, digest):
        body = [
            'test "%s" {' % title,
            "    let report = %s" % call,
            "    assert report.kind is .%s" % kind,
            "    assert report.supplied_levels==%d" % levels,
            "    assert report.direct_parents==%d" % direct,
        ]
        if digest:
            body.append('    assert eq(report.recomputed, unhex("%s"))' % digest)
        else:
            body.append("    assert report.recomputed.len()==0")
        body.extend([
            "    assert report.parents_inferred==false",
            "    assert report.higher_levels_added==0",
            "    assert !current_adoption_allowed()",
            "}",
            "",
        ])
        lines.extend(body)
    expect("control protobuf", "adapt_protobuf_hex(control_proto())", "Match", 61, direct_count(records["control"]["header"]), CONTROL_ID)
    expect("control public json", "adapt_json(control_json())", "Match", 61, direct_count(records["control"]["header"]), CONTROL_ID)
    expect("control rpc-core json", "adapt_json(control_core())", "Match", 61, direct_count(records["control"]["header"]), CONTROL_ID)
    expect("corpus protobuf", "adapt_protobuf_hex(corpus_proto())", "Match", 61, direct_count(records["corpus"]["header"]), CORPUS_ID)
    expect("corpus public json", "adapt_json(corpus_json())", "Match", 61, direct_count(records["corpus"]["header"]), CORPUS_ID)
    expect("point protobuf", "adapt_protobuf_hex(point_proto())", "Mismatch", 1, 3, POINT_LOCK)
    expect("point public json", "adapt_json(point_json())", "Mismatch", 1, 3, POINT_LOCK)
    expect("point spaced json", "adapt_json(point_spaced())", "Mismatch", 1, 3, POINT_LOCK)
    expect("point official blueWork", "adapt_json(point_work())", "Mismatch", 1, 3, POINT_LOCK)
    expect("parent protobuf", "adapt_protobuf_hex(parent_proto())", "Mismatch", 1, 3, PARENT_LOCK)
    expect("parent public json", "adapt_json(parent_json())", "Mismatch", 1, 3, PARENT_LOCK)
    expect("dropped level", "adapt_protobuf_hex(dropped_proto())", "Mismatch", 60, direct_count(records["control"]["header"]), DROPPED_LOCK)
    expect("version above u16", 'adapt_protobuf_hex("08808004")', "Bounds", 0, 0, "")
    expect("p2p cumulative level", "adapt_protobuf_hex(p2p_proto())", "InvalidShape", 0, 0, "")
    expect("p2p ordered hash message", "adapt_protobuf_hex(p2p_ordered())", "InvalidHex", 0, 0, "")
    expect("uppercase merkle", "adapt_protobuf_hex(upper_proto())", "InvalidHex", 0, 0, "")
    expect("truncated tag", 'adapt_protobuf_hex("08")', "Truncated", 0, 0, "")
    expect("missing claimed hash", "adapt_protobuf_hex(missing_proto())", "Truncated", 0, 0, "")
    expect("rest envelope", 'adapt_json("{\\"verboseData\\":{\\"hash\\":\\"640d362f902a8e47d751f41114261adf63347495ca829e9324a64de54d7177a5\\"},\\"version\\":2}")', "InvalidShape", 0, 0, "")
    expect("empty protobuf", 'adapt_protobuf_hex("")', "Malformed", 0, 0, "")
    expect("odd protobuf hex", 'adapt_protobuf_hex("0")', "InvalidHex", 0, 0, "")
    expect("empty json", 'adapt_json("")', "Malformed", 0, 0, "")
    text = "\n".join(lines).replace("\r\n", "\n")
    if not text.endswith("\n"):
        text += "\n"
    (HERE / "tests.blood").write_bytes(text.encode("ascii"))
    print("WROTE tests.blood", len(text))

def prove():
    tests = (HERE / "tests.blood").read_bytes()
    assert b"\r" not in tests
    specs = {
        "control": (CONTROL_ID, True),
        "corpus": (CORPUS_ID, True),
        "point": (POINT_LOCK, False),
        "parent": (PARENT_LOCK, False),
    }
    for name, (lock, matches) in specs.items():
        record = load_record(name + ".json")
        header = record["header"]
        claimed = record["hash"]
        got = digest_of(header)
        assert got == (claimed if matches else lock)
        assert got != claimed or matches
        encoded = encode_protobuf(header, claimed)
        numbers, strings, parents = decode_protobuf(encoded)
        assert strings[10] == to_rpc_hex(header["blueWork"])
        assert strings[15] == claimed
        assert numbers[1] == int(header["version"])
        assert len(parents) == len(header["parents"])
        rebuilt = json.loads(json.dumps(header))
        rebuilt["parents"] = [{"parentHashes": level} for level in parents]
        rebuilt["blueWork"] = strings[10]
        assert digest_of(rebuilt) == got
        marker = ("fn %s_proto()->str{%s}" % (name, blood_quote(encoded.hex()))).encode("ascii")
        assert marker in tests, name
        json_marker = ("fn %s_json()->str{%s}" % (name, blood_quote(public_json(header, claimed)))).encode("ascii")
        assert json_marker in tests, name
        print("PASS", name, "levels", len(parents), "direct", direct_count(header), "digest", got)
    control = load_record("control.json")
    dropped = json.loads(json.dumps(control["header"]))
    dropped["parents"] = dropped["parents"][:-1]
    assert digest_of(dropped) == DROPPED_LOCK
    assert (tag(1, 0) + varint(65536)).hex() == "08808004"
    assert b"parents_inferred==false" in tests
    assert b"current_adoption_allowed" in tests
    core = ("fn control_core()->str{%s}" % blood_quote(core_json(control["header"], control["hash"]))).encode("ascii")
    assert core in tests
    print("PASS protobuf roundtrip, dropped level, and embedded documents")

def blood_executable():
    chosen = os.environ.get("BLOOD_EXE", "").strip()
    if chosen:
        return chosen
    found = shutil.which("blood")
    if not found:
        raise SystemExit("blood executable not found; set BLOOD_EXE or put blood on PATH")
    return found

def stage(engine):
    exe = blood_executable()
    import tempfile
    with tempfile.TemporaryDirectory(prefix="rpc004-") as name:
        dest = Path(name)
        parser = dest / "header-parser"
        parser.mkdir()
        for filename in ("package.blood", "header.blood", "hash.blood", "parse.blood"):
            source = HEADER / filename
            target = parser / filename
            shutil.copyfile(source, target)
            assert target.read_bytes() == source.read_bytes()
            print("PASS header-parser", filename, hashlib.sha256(source.read_bytes()).hexdigest())
        adapter = dest / "adapter"
        adapter.mkdir()
        for source in sorted(HERE.glob("*.blood")):
            shutil.copyfile(source, adapter / source.name)
        (dest / "workspace.blood").write_bytes(
            b'Workspace { members: ["header-parser", "adapter"], toolchain: "0.0.22" }\n'
        )
        env = dict(os.environ)
        env["BLOOD_TOOLCHAIN_AUTO"] = "0"
        env["BLOOD_OFFLINE"] = "1"
        env["BLOOD_NO_VERDICT_CACHE"] = "1"
        subprocess.run([exe, "check"], cwd=dest, env=env, check=True)
        lint = subprocess.run([exe, "lint", "adapter"], cwd=dest, env=env, check=True, capture_output=True)
        lint_text = lint.stdout.decode("utf-8", "replace") + lint.stderr.decode("utf-8", "replace")
        print(lint_text.strip())
        if "lint findings" in lint_text and "0 lint findings" not in lint_text:
            raise SystemExit("lint findings")
        command = [exe, "test", "adapter", "--engine", engine, "--timeout", "180"]
        if engine == "native":
            command.append("--release")
        subprocess.run(command, cwd=dest, env=env, check=True)
        print("PASS blood", engine)

def main():
    if "--init" in sys.argv:
        init_fixtures()
    if "--emit" in sys.argv:
        emit_tests()
    prove()
    if "--engine" in sys.argv:
        engine = sys.argv[sys.argv.index("--engine") + 1]
        if engine not in ("vm", "native"):
            raise SystemExit("engine must be vm or native")
        stage(engine)
    print("PASS verify")

if __name__ == "__main__":
    main()
