#!/usr/bin/env python3
"""Reproduce the one-field-tag BK003 lint correction on original pinned stages.
Source-only. No compiler execution, socket activity, or durable-state access.
The original PR138 package, its source ledger and its receipts are never rewritten.
"""
import argparse, hashlib, json, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REL = 'smt-live-client/peer_service.blood'
MARK = b'priv struct OnDemandProgress{protocol:Option<u32>,reader:Option<u8>,pong:bool}'
OLD_SRC = '10288abddfe3032d29356ded3a6f4b0574ef938219a23ce523db46cde8b68d6f'
NEW_SRC = '4aa7dd5090df99c5f2ce43e2c4d73819d7ff84bcf232bc8551cc50341c1cc30c'
OLD_PATCH = '3da58c568948d8b2b657d88f573f3d755bfb7dc56b565f15e758d826529b799a'
NEW_PATCH = 'b638d5144e0f04e6a99a219e252ac251d8aeb3e7783cba8437609ffe1116362c'
OLD_PEER_LEDGER = 'f27f6d8a5d1f7e88719f0eecb74d7f3238127c4f058a93f32944e8fc36287e61'
NEW_PEER_LEDGER = '972630225f1b5b60f1b5dddf6b20524a446a3b5ad97b18025af8d4d832436b56'
OLD_NATIVE_RECEIPT = '4a25535a5a9ad8d18b8f9cfc347cd147bcb6aabc77b1efd1fad2a7fb0d789a7a'
OLD_SOURCE_DELTA = '6340c9211815ccb69868e75b395ed16bb1ea4e77f94a7d877e373c4d9f8f2061'

def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
def manifest(folder):
    files=[f for f in folder.rglob('*') if f.is_file()]
    assert all(not f.is_symlink() for f in files)
    return {str(f.relative_to(folder)):sha(f) for f in files}

def replace_once(raw,old,new):
    assert raw.count(old)==1
    return raw.replace(old,new)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--original-package',type=Path,required=True)
    ap.add_argument('--recovered',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True,help='new empty disposable path (must not already exist)')
    a=ap.parse_args()
    old=a.original_package.resolve(strict=True)
    source=a.recovered.resolve(strict=True)
    out=a.out.resolve()
    assert not out.exists()
    assert out!=old and out!=source and old not in out.parents and source not in out.parents and out not in old.parents and out not in source.parents
    orig={n:sha(old/n) for n in ('provider.patch','PEER-CANDIDATE-SHA256.json','RECEIVER-CANDIDATE-SHA256.json','QA-CANDIDATE-SHA256.json','PURE-COMPONENT-SHA256.json','NATIVE-BUILD-VERIFICATION.json','SOURCE-DELTA.json','stage_candidate.py')}
    pins={'provider.patch':OLD_PATCH,'PEER-CANDIDATE-SHA256.json':OLD_PEER_LEDGER,'NATIVE-BUILD-VERIFICATION.json':OLD_NATIVE_RECEIPT,'SOURCE-DELTA.json':OLD_SOURCE_DELTA}
    assert all(orig[n]==h for n,h in pins.items())
    assert sha(HERE/'provider-copy.patch')==NEW_PATCH
    assert sha(HERE/'PEER-COPY-CANDIDATE-SHA256.json')==NEW_PEER_LEDGER
    out.mkdir()
    native=out/'native'
    subprocess.run([sys.executable,'-B',str(old/'stage_candidate.py'),'--recovered',str(source),'--out',str(native)],check=True)
    f=native/'peer'/REL
    before=manifest(native/'peer')
    assert before==json.loads((old/'PEER-CANDIDATE-SHA256.json').read_text())
    assert sha(f)==OLD_SRC
    f.write_bytes(replace_once(f.read_bytes(),MARK,b'@derive(Copy)\n'+MARK))
    assert sha(f)==NEW_SRC
    after=manifest(native/'peer')
    assert len(before)==len(after)==385 and [n for n in before if before[n]!=after[n]]==[REL]
    assert after==json.loads((HERE/'PEER-COPY-CANDIDATE-SHA256.json').read_text())
    raw=(old/'provider.patch').read_bytes()
    revised=replace_once(raw,b'@@ -26,36 +31,71 @@',b'@@ -26,36 +31,72 @@')
    revised=replace_once(revised,b'+'+MARK,b'+@derive(Copy)\n+'+MARK)
    assert revised==(HERE/'provider-copy.patch').read_bytes()
    # Compare exact freshly patched tree against source derived by original
    # staging followed by the one explicit attribute; no fuzz or offset edits.
    replay=out/'corrected-patch-replay'
    shutil.copytree(source/'peer-sources',replay)
    subprocess.run(['patch','-p1','--batch','--fuzz=0','--forward','-i',str(HERE/'provider-copy.patch')],cwd=replay,check=True)
    assert manifest(replay)==after
    for role,ledger in [('receiver','RECEIVER-CANDIDATE-SHA256.json'),('qa','QA-CANDIDATE-SHA256.json'),('component','PURE-COMPONENT-SHA256.json')]:
        assert manifest(native/role)==json.loads((old/ledger).read_text())
    assert all(sha(old/n)==h for n,h in orig.items())
    print(json.dumps({'old_source':OLD_SRC,'new_source':NEW_SRC,'old_provider_patch':OLD_PATCH,'new_provider_patch':NEW_PATCH,'new_peer_ledger':NEW_PEER_LEDGER,'peer_files':385,'receiver_files':390,'qa_files':391,'component_files':15,'old_stage_helper_receipts_untouched':True,'full_corrected_patch_replay_equal':True,'new_native_or_socket_evidence':False},indent=2))

if __name__=='__main__':
    main()
