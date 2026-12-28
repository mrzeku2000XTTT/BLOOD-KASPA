"""REVIEW-READY V2 PROPOSAL: source-only stage of separate BK005 typed H2 setup test fixture.

Never edits the published/default provider. No compiler, socket or runtime
execution; only create a new explicitly named local test-only source directory.
"""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
REL='smt-live-client/peer_service.blood'
BASE='6a45d24e21d05bc840c5b267037d787dcd53a8571f6dbf80ebb3a73d415abcac'
CANDIDATE='aa2239997bf6f037f20f30e13009f85683f9b67ebe7a5785b1b29d956d370acc'
BASE_LEDGER='010d2d8a4024e84cd163e8efadf40492bd72c1637a44739f1c1b9311c416eb7a'
CANDIDATE_LEDGER='53c28d66ef7c67f90da61bf333150b0e5efd90d31d22a33da4c0319b135615fe'
PATCH='6105d1ed038c81f95cf1c569668e323f1b7276411fe1cfef8c17e2a0f3720eb3'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def files(p):
    entries=[f for f in p.rglob('*') if f.is_file()]
    assert all(not f.is_symlink() for f in entries)
    return {f.relative_to(p).as_posix():sha(f) for f in entries}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-peer-stage',type=Path,required=True)
    p.add_argument('--published-ledger',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--fixture-only-source',action='store_true',required=True)
    a=p.parse_args()
    base=a.baseline_peer_stage.resolve(strict=True);out=a.out.resolve()
    assert a.fixture_only_source and not out.exists()
    assert out.name=='bk005-fixture-only-h2-setup-provider-source-v2'
    assert out!=base and base not in out.parents and out not in base.parents
    manifest=a.published_ledger.resolve(strict=True)
    assert sha(manifest)==BASE_LEDGER
    old=json.loads(manifest.read_text())
    assert len(old)==386 and files(base)==old and old[REL]==BASE
    patch=HERE/'TEST-ONLY-h2-setup-fixture.patch'
    proposal=HERE/'TEST-ONLY-PEER-CANDIDATE-SHA256.json'
    assert sha(patch)==PATCH and sha(proposal)==CANDIDATE_LEDGER
    expected=json.loads(proposal.read_text())
    assert len(expected)==386 and {k for k in old if old[k]!=expected[k]}=={REL}
    assert expected[REL]==CANDIDATE
    shutil.copytree(base,out)
    subprocess.run(['patch','-p1','--batch','--fuzz=0','--forward','-i',str(patch)],cwd=out,check=True)
    assert files(out)==expected and sha(out/REL)==CANDIDATE
    assert files(base)==old
    print(json.dumps({'stage_only':True,'test_fixture_only':True,'source_files':386,'changed_paths':[REL],'baseline_provider_sha256':BASE,'TEST_ONLY_provider_sha256':CANDIDATE,'actual_native_execution':False,'actual_os_setup_failure':False,'actual_socket_execution':False,'published_default_unchanged':True},indent=2))
if __name__=='__main__':main()
