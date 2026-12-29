"""Stage the ordinary IBD receiver without changing frozen peer snapshots."""
import argparse
from hashlib import sha256
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "peer-ibd-session"
WIRE = Path("deps/block-transport/deps/peer-header/transport/wire.blood")
SESSION = Path("session/session.blood")


def checked(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Unexpected source: {path.name}")
    return data.decode()


def replace(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"Expected a single match for {before}")
    return text.replace(before, after)


def stage(dest, *, baseline=False):
    manifest = checked(BASE / "SNAPSHOTS.sha256", "a7458c29a25a44b4e958b71ac8b8540ac8f697fe2e07ec55071ba16078263603")
    inputs = {
        Path("workspace.blood"): "79d12be448394ebd692e99fa9cb3ffbc67945b8ff63af073ea47c947bdef1070",
        SESSION: "2644220e96497a42639d895051bbe432cb6f268d105154fae12a2265b83bdce9",
        Path("session/package.blood"): "e63f6dff676c5a1b3ccf4a4e7cbe20911a624cddaf8f0dd5c1962344aac71a08",
        Path("session/protoc_fixtures.blood"): "cce88b1f22d17f954fd0fe607a23999db74c9c87745d91370cb8b0b11febd2bd",
        Path("session/session_tests.blood"): "af82920eab6f98c122474451cae66386e2484a676617f6f0c8392cc2de8769cc",
    }
    for row in manifest.splitlines():
        digest, name, _ = row.split("  ")
        inputs[Path(name)] = digest
    sources = {name: checked(BASE / name, digest) for name, digest in inputs.items()}
    dest.mkdir()
    for name, text in sources.items():
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text.encode())
    shutil.copyfile(HERE / "guard_tests.blood", dest / "session/guard_tests.blood")
    if baseline:
        return

    # Both paths retain the original decoder and allocation guards. Only
    # ordinary RequestHeaders can include the final highest-reached header.
    wire, session = sources[WIRE], sources[SESSION]
    signature = "pub fn decode_headers_chunk(data:[u8])->Option<Vec<HeaderWitness>> {"
    wire = replace(wire, signature, signature + """
    decode_bounded(data,MAX_CHUNK_HEADERS)
}

pub fn decode_ordinary_headers_chunk(data:[u8])->Option<Vec<HeaderWitness>> {
    decode_bounded(data,MAX_CHUNK_HEADERS+1)
}

priv fn decode_bounded(data:[u8],limit:u64)->Option<Vec<HeaderWitness>> {""")
    wire = replace(wire, "out.len()>=MAX_CHUNK_HEADERS", "out.len()>=limit")
    session = replace(session, "let .Some(chunk)=kaspa.peerheader.decode_headers_chunk(data) else",
                      """let decoded=if s.phase==.Headers {
        kaspa.peerheader.decode_ordinary_headers_chunk(data)
    } else {
        kaspa.peerheader.decode_headers_chunk(data)
    }
    let .Some(chunk)=decoded else""")
    (dest / WIRE).write_bytes(wire.encode())
    (dest / SESSION).write_bytes(session.encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path, help="new workspace directory")
    stage(parser.parse_args().dest)
