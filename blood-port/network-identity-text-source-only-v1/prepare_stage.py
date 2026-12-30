"""Portable exact source verifier / optional explicit fresh stage materializer.
No compiler, subprocess, socket, network, mount, namespace, or tool download.
This source-only utility does not authorize a runtime lane.
"""
from pathlib import Path
import argparse,hashlib,json,re
H=Path(__file__).resolve().parent
BASE='71c6b237a37b47dca418d6c11d5b4576709725b0e03e899e448d71283c04554b'
STAGE='738332017816ca93095c2e3966fd055fe3ff6ca3c482b23b892fae82d9f0fdc1'
RUST='b1b05d9c2fb7f7deacf6030ac174bf5905203642cc30b7f4d86c0c76c48d8358'
ROWS='743a33fbc8423f3966da70776a1da7a7784a4c7abb9c59f93a02495d4ddf0b8d'
SHA=lambda b:hashlib.sha256(b).hexdigest()
GIT=lambda b:hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def pin(root,name,digest=None):
    n=Path(name);assert not n.is_absolute() and '..'not in n.parts and n.parts,name
    p=root/n;assert p.resolve().is_relative_to(root.resolve()) and p.is_file() and not p.is_symlink(),name
    b=p.read_bytes();assert digest is None or SHA(b)==digest,name;return b
def ledger(raw):
    rows=[s.split('  ',1)for s in raw.decode('utf-8').splitlines()]
    assert len(rows)==len(set(n for h,n in rows))
    assert all(re.fullmatch('[0-9a-f]{64}',h)and not Path(n).is_absolute()and '..'not in Path(n).parts for h,n in rows)
    return {n:h for h,n in rows}
def closure(repo,rust,manifest_sha):
    assert re.fullmatch('[0-9a-f]{64}',manifest_sha)
    for n,h in ledger(pin(H,'PACKAGE-SHA256.txt',manifest_sha)).items():pin(H,n,h)
    src=json.loads(pin(H,'SOURCE-PINS.json'));provenance=json.loads(pin(H,'DRAFT-PROVENANCE.json'))
    assert len(src['main_source_pins'])==11 and len(src['original_source_pins'])==6 and src['rust_commit']=='2607c4629fe3eddad4e957247c6955358fc96e04'
    for group,root in [('main_source_pins',repo/'blood-port'),('original_source_pins',rust)]:
        for r in src[group]:
            b=pin(root,r['path'],r['sha256']);assert len(b)==r['bytes']and GIT(b)==r['git_blob'],r['path']
    for n,r in provenance['exact_source_payloads'].items():assert len(pin(H,n,r['sha256']))==r['bytes']
    old=ledger(pin(H,'BASE-STAGE-SHA256.txt',BASE));new=ledger(pin(H,'PROPOSED-STAGE-SHA256.txt',STAGE));base=repo/'blood-port/consensus-params-activation'
    assert set(old)=={'package.blood','params.blood','params_tests.blood','genesis.blood'} and set(new)-set(old)=={'network_identity.blood','network_identity_tests.blood'} and all(new[n]==h for n,h in old.items())
    data={n:pin(base,n,h)if n in old else pin(H,'overlay/'+n,h)for n,h in new.items()}
    assert len(data)==6 and sum(map(len,data.values()))==162969 and b'caps: []'in data['package.blood']
    names=json.loads(pin(H,'TEST-NAMES.json'));a=re.findall(r'^test "([^"\n]+)" \{',data['params_tests.blood'].decode(),re.M);b=re.findall(r'^test "([^"\n]+)" \{',data['network_identity_tests.blood'].decode(),re.M)
    assert a==names['prior_test_names'] and b==names['additive_test_names'] and len(a)==109 and len(b)==6 and len(set(a+b))==115
    pin(H,'original_network_text_projection.rs',RUST);assert len(pin(H,'EXPECTED-RUST-OUTPUT.tsv',ROWS).splitlines())==112
    return data,new

def canonical_scratch_target(arg,repo,rust):
    # Work under a caller-provided already-qualified scratch parent only.
    # Never create or modify an original checkout or its descendants.
    p=arg.absolute();assert p.parent.exists();parent=p.parent.resolve(strict=True);out=parent/p.name
    assert p==out and p.name not in ('','.','..') and not out.is_symlink() and parent.is_dir()
    assert all(out!=root and root not in out.parents and out not in root.parents for root in (repo,rust,H))
    return out

def verify_stage(out,want):
    assert out.is_dir()and not out.is_symlink()
    entries=list(out.iterdir());assert len(entries)==6 and all(x.is_file()and not x.is_symlink()for x in entries)
    assert {x.name:SHA(x.read_bytes())for x in entries}==want
    assert sum(x.stat().st_size for x in entries)==162969

def main():
    if not __debug__:raise RuntimeError('assertion-free source verification forbidden')
    a=argparse.ArgumentParser(description='Verify exact source inputs. Optional fresh stage creation requires explicit destination; this is not runtime authorization.')
    a.add_argument('--repo-root',type=Path,required=True);a.add_argument('--rust-reference-root',type=Path,required=True);a.add_argument('--manifest-sha256',required=True)
    m=a.add_mutually_exclusive_group();m.add_argument('--materialize',type=Path);m.add_argument('--verify-stage',type=Path)
    q=a.parse_args();repo=q.repo_root.resolve(strict=True);rust=q.rust_reference_root.resolve(strict=True)
    assert repo.is_dir()and rust.is_dir()
    data,want=closure(repo,rust,q.manifest_sha256)
    status='SOURCE_CLOSURE_VERIFIED_IN_MEMORY_NOT_RUNTIME'
    if q.materialize:
        out=canonical_scratch_target(q.materialize,repo,rust);assert not out.exists()and not out.is_symlink()
        out.mkdir(exist_ok=False)
        for n,b in data.items():
            with (out/n).open('xb')as f:f.write(b)
        verify_stage(out,want);status='FRESH_SOURCE_STAGE_BYTES_VERIFIED_NOT_RUNTIME'
    elif q.verify_stage:
        verify_stage(canonical_scratch_target(q.verify_stage,repo,rust),want);status='EXISTING_SOURCE_STAGE_BYTES_VERIFIED_NOT_RUNTIME'
    print(json.dumps({'status':status,'stage_ledger_sha256':STAGE,'source_files':6,'source_bytes':162969,'retained_sources':4,'new_sources':2,'prior_named_tests':109,'new_named_tests':6,'expected_rust_rows':112,'actual_compiler_or_vm_native':False,'current_authority':False},sort_keys=True))

if __name__=='__main__':main()
