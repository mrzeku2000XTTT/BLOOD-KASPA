"""Read-only comparison of caller-supplied output files. Never runs a compiler.
Matching supplied files is not proof that processes were executed or approved.
"""
from pathlib import Path
import argparse,hashlib,json,re
H=Path(__file__).resolve().parent
ROWS='743a33fbc8423f3966da70776a1da7a7784a4c7abb9c59f93a02495d4ddf0b8d'
RUST='b1b05d9c2fb7f7deacf6030ac174bf5905203642cc30b7f4d86c0c76c48d8358'
SHA=lambda b:hashlib.sha256(b).hexdigest()
def regular(p):
    assert p.is_file()and not p.is_symlink()and p.stat().st_size<=1024**2,p
    b=p.read_bytes();assert len(b)<=1024**2,p;return b
def digest_regular(p,size):
    assert p.is_file()and not p.is_symlink()and p.stat().st_size==size,p
    h=hashlib.sha256()
    with p.open('rb')as f:
        for b in iter(lambda:f.read(1024**2),b''):h.update(b)
    assert p.is_file()and not p.is_symlink()and p.stat().st_size==size,p
    return h.hexdigest()
def summary(n):return f'ok listed=0 picked={n} executed={n} passed={n} failed=0 skipped=0 refused=0'
def native_ok(b,names):
    try:rows=[s.strip()for s in b.decode('utf-8').splitlines()if s.strip()]
    except UnicodeDecodeError:return False
    expected={f'kaspa.consensus_params.{n} (depth 0, Direct) release'for n in names}
    if not rows or rows[0]!='query-v2 test scope=workspace release=true'or rows[-1]!=summary(len(names))or len(expected)!=len(names):return False
    i=1;seen=set()
    while i<len(rows)-1:
        n=rows[i]
        if n not in expected or n in seen or i+1>=len(rows)-1 or rows[i+1]!='pass cases=1':return False
        seen.add(n);i+=2
        if i<len(rows)-1 and rows[i]=='()':i+=1
    return i==len(rows)-1 and seen==expected

def main():
    if not __debug__:raise RuntimeError('assertion-free verification forbidden')
    a=argparse.ArgumentParser(description='Check supplied local evidence bytes only, never execution proof')
    a.add_argument('--evidence-dir',type=Path,required=True);a.add_argument('--reference-copy',type=Path,required=True);a.add_argument('--binary',type=Path,required=True);a.add_argument('--expected-binary-sha256',required=True);a.add_argument('--expected-binary-bytes',type=int,required=True)
    q=a.parse_args();d=q.evidence_dir.resolve(strict=True);assert d.is_dir();assert re.fullmatch('[0-9a-f]{64}',q.expected_binary_sha256)and q.expected_binary_bytes>0
    expected=regular(H/'EXPECTED-RUST-OUTPUT.tsv');assert SHA(expected)==ROWS and len(expected.splitlines())==112
    assert SHA(regular(q.reference_copy))==RUST;assert digest_regular(q.binary,q.expected_binary_bytes)==q.expected_binary_sha256
    names=json.loads(regular(H/'TEST-NAMES.json'));allnames=names['prior_test_names']+names['additive_test_names'];assert len(names['prior_test_names'])==109 and len(names['additive_test_names'])==6 and len(set(allnames))==115
    cases={'rust-build':b'','rust-a':expected,'rust-b':expected,'blood-check':b'ok: check\n','blood-lint':b'ok: 0 lint findings\n','blood-vm':summary(115).encode()+b'\n'}
    receipt={}
    for n,want in cases.items():
        b=regular(d/(n+'.out'));e=regular(d/(n+'.err'));assert b==want and e==b'',n
        receipt[n]={'out_sha256':SHA(b),'out_bytes':len(b),'stderr_sha256':SHA(e)}
    b=regular(d/'blood-native.out');e=regular(d/'blood-native.err');assert e==b''and native_ok(b,allnames),'native exact named output mismatch'
    receipt['blood-native']={'out_sha256':SHA(b),'out_bytes':len(b),'stderr_sha256':SHA(e)}
    print(json.dumps({'status':'SUPPLIED_OUTPUT_FILES_MATCH_EXPECTATIONS_NOT_EXECUTION_PROOF','expected_rows_in_each_rust_output':112,'expected_named_blood_groups_in_each_engine':115,'reference_source_sha256':RUST,'supplied_binary_sha256':q.expected_binary_sha256,'supplied_binary_bytes':q.expected_binary_bytes,'files':receipt,'process_execution_proven':False,'current_authority':False},sort_keys=True))

if __name__=='__main__':main()
