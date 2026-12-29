#!/usr/bin/env python3
"""Read-only exact source closure verifier. Never creates a stage, runs a tool,
opens a socket, changes capabilities, tests privacy, or executes Blood/Rust.
Requires an independently bound manifest and supplied read-only source trees.
"""
import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import Path, PurePosixPath

H = lambda b: hashlib.sha256(b).hexdigest()
G = lambda b: hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()
HEX64 = re.compile(r'[0-9a-f]{64}\Z')
MAX_SOURCE_BYTES = 2_000_000
P = Path(__file__).resolve().parent


def require(cond, detail):
    if not cond:
        raise SystemExit('SOURCE_CLOSURE_HOLD: ' + detail)


def parts(name):
    require(isinstance(name, str) and '\\' not in name and not name.startswith('/') and ':' not in name, 'unsafe relative path')
    q = PurePosixPath(name)
    require(q.parts and all(x not in ('', '.', '..') for x in q.parts) and q.as_posix() == name, 'noncanonical relative path')
    return q.parts


def read(root, name, expected_size=None):
    root = root.resolve(strict=True)
    q = root
    for n in parts(name):
        q = q / n
        require(not q.is_symlink(), 'Symlink not accepted: ' + name)
    before = q.stat()
    require(stat.S_ISREG(before.st_mode), 'not a regular source file: ' + name)
    require(before.st_size <= MAX_SOURCE_BYTES and (expected_size is None or expected_size == before.st_size), 'bounded source length mismatch: ' + name)
    with q.open('rb') as fh:
        raw = fh.read(MAX_SOURCE_BYTES + 1)
    after = q.stat()
    key = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns, s.st_mode)
    require(key(before) == key(after) and len(raw) == before.st_size, 'source changed during read: ' + name)
    return raw


def sha_ledger(raw):
    result = {}
    for line in raw.decode('utf-8').splitlines():
        h, sep, n = line.partition('  ')
        require(sep and HEX64.fullmatch(h) and n not in result, 'bad or duplicate ledger row')
        parts(n)
        result[n] = h
    require(raw == render(result), 'noncanonical ledger')
    return result


def render(rows):
    return ''.join(f'{h}  {n}\n' for n, h in sorted(rows.items())).encode()


def exact_files(root):
    out = set()
    for parent, dirs, files in os.walk(root, followlinks=False):
        for name in dirs:
            require(not (Path(parent) / name).is_symlink(), 'symlink in release package')
        for name in files:
            q = Path(parent) / name
            require(not q.is_symlink() and stat.S_ISREG(q.stat().st_mode), 'nonregular release package file')
            out.add(q.relative_to(root).as_posix())
    return out


def exact_pinned(root, row, name='path'):
    p = row[name]
    raw = read(root, p, row['bytes'])
    require(H(raw) == row['sha256'] and G(raw) == row['git_blob'], 'pinned source mismatch: ' + p)
    return raw


def verify(repo, rust, expected_manifest):
    require(HEX64.fullmatch(expected_manifest), 'expected external manifest SHA missing')
    manifest = read(P, 'PACKAGE-SHA256.txt')
    require(H(manifest) == expected_manifest, 'manifest not independently pinned')
    listed = sha_ledger(manifest)
    require(exact_files(P) == set(listed) | {'PACKAGE-SHA256.txt'}, 'release file set drift')
    pkg = {}
    for n, h in listed.items():
        b = read(P, n)
        require(H(b) == h, 'payload hash mismatch: ' + n)
        pkg[n] = b
    rpin = json.loads(pkg['REPOSITORY-SOURCE-PINS.json'])
    require(len(rpin['files']) == 62, 'source pin count')
    repos = {}
    for row in rpin['files']:
        require(row['path'] not in repos and row['path'].startswith('blood-port/'), 'repo pin duplicate or drift')
        repos[row['path']] = exact_pinned(repo, row)
    rustpin = json.loads(pkg['ORIGINAL-RUST-REFERENCE-PINS.json'])
    require(rustpin['commit'] == '2607c4629fe3eddad4e957247c6955358fc96e04' and len(rustpin['files']) == 14, 'original source pin set')
    seen = set()
    for row in rustpin['files']:
        require(row['path'] not in seen, 'duplicate original source reference')
        seen.add(row['path'])
        b = exact_pinned(rust, row)
        if 'span_lines_inclusive' in row:
            s, e = row['span_lines_inclusive']
            lines = b.splitlines(keepends=True)
            require(1 <= s <= e <= len(lines) and H(b''.join(lines[s-1:e])) == row['span_sha256'], 'original method span mismatch')
    stages = json.loads(pkg['SOURCE-MAP.json'])['stages']
    require(set(stages) == {'PURE-FIXTURE', 'LOCAL-FIXTURE'}, 'two independent scope requirement')
    reconstructed = {}
    complete = {}
    testplan = json.loads(pkg['TEST-BOUNDARIES.json'])
    consumed_payloads = set()
    expected = {'PURE-FIXTURE': (38, 193018, '103aa0c13c1063b3b882b56666d3a680feccdce1bce14d06f24f528316d2ca83', 45),
                'LOCAL-FIXTURE': (65, 841107, '9599655c903985d4e9685d6351430de60eee60f4ba440aaa9b458ef8faa82d84', 49)}
    for label, (n, total, pin, groups) in expected.items():
        stage = stages[label]
        rows, source = {}, {}
        for row in stage['entries']:
            p, o = row['stage_path'], row['source_path']
            parts(p); parts(o)
            require(p not in rows, 'duplicate stage path: ' + p)
            if row['source_kind'] == 'repository':
                require(o in repos, 'unbound repo input: ' + o)
                b = repos[o]
            elif row['source_kind'] == 'package':
                require(o in pkg and o.startswith('source-overlay/'), 'unbound source payload: ' + o)
                b = pkg[o]
                consumed_payloads.add(o)
            else:
                raise SystemExit('SOURCE_CLOSURE_HOLD: unknown source kind')
            require(len(b) == row['bytes'] and H(b) == row['sha256'] and G(b) == row['git_blob'], 'stage input pin mismatch: ' + p)
            rows[p] = H(b); source[p] = b
        require(len(rows) == stage['files'] == n and sum(map(len, source.values())) == stage['bytes'] == total, 'stage count / source length drift')
        ledger = render(rows)
        require(H(ledger) == stage['stage_ledger_sha256'] == pin and ledger == pkg[label + '-STAGE-SHA256.txt'], 'stage closure ledger mismatch')
        # No executable entry or broad capability in a pure dependency.
        prefix = 'pure/' if label == 'PURE-FIXTURE' else ''
        require(prefix + 'workspace.blood' in source, 'workspace source missing')
        for p, b in source.items():
            if label == 'PURE-FIXTURE': require(p.startswith(prefix), 'pure root escape')
            if label == 'LOCAL-FIXTURE': require(not p.startswith('guardprivacy/'), 'privacy root must remain separate')
            if p.endswith('package.blood'):
                require(not re.search(rb'\bentry\s*:', b), 'standalone entry forbidden')
                wanted = rb'caps\s*:\s*\[\.Net,\.Clock\]' if label == 'LOCAL-FIXTURE' and p == 'capture-guard/package.blood' else rb'caps\s*:\s*\[\s*\]'
                require(re.search(wanted, b), 'package capability drift: ' + p)
            if p.endswith('.blood'):
                require(not re.search(rb'\b(?:pub\s+)?fn\s+main\s*\(', b), 'standalone function entry forbidden')
        names = []
        testprefix = prefix + 'capture-guard/'
        for p, b in sorted(source.items()):
            if p.startswith(testprefix):
                for name in re.findall(r'^test\s+"([^"\n]+)"\s*\{', b.decode('utf-8'), re.M):
                    names.append({'name':name,'stage_path':p})
        require(len(names) == groups and len({r['name'] for r in names}) == groups and names == testplan['groups'][label], 'proposed test name inventory drift')
        reconstructed[label] = rows
        complete[label] = source
    require(consumed_payloads == {n for n in pkg if n.startswith('source-overlay/')}, 'unused source overlay payload')
    pure = reconstructed['PURE-FIXTURE']; local = reconstructed['LOCAL-FIXTURE']
    old_path = 'blood-port/tn10-guard-range-high-last-pure-verified/STAGE-SHA256.txt'
    prior34 = sha_ledger(repos[old_path]); require(H(repos[old_path]) == 'c597fff15866ef728c79f418b3fdc30e72ee17d33c023f2dfa782b59a8635257' and len(prior34) == 34, 'prior actual pure ledger')
    require({n for n,h in prior34.items() if pure.get(n)!=h} == {'pure/capture-guard/package.blood'} and set(prior34) < set(pure), 'unexpected older pure path delta')
    prior35 = sha_ledger(pkg['PRIOR-PURE-35-STAGE-SHA256.txt']); require(H(pkg['PRIOR-PURE-35-STAGE-SHA256.txt']) == '8e2efa9f96220d67aad4b8714a75f6e72b167cdb7a3aab918c773d1757bf1c44' and len(prior35) == 35 and all(pure.get(n)==h for n,h in prior35.items()), 'prior source54 mismatch')
    planpath = 'blood-port/tn10-guard-offline-verification/future-tn10-pure-guard-only-lane-13/package/PURE-ONLY-STAGE-PLAN.json'
    privplan = json.loads(repos[planpath]); orig = {r['path']:r['sha256'] for r in privplan['files']}
    for n in ('pure/guardprivacy/package.blood','pure/guardprivacy/probe.blood','pure/capture-guard/move_probe.blood'):
        require(orig[n] == pure[n] == prior34[n], 'original privacy source mismatch')
    probepath = 'blood-port/tn10-guard-offline-verification/future-tn10-guard-split-library-08/package/PROBE-MATRIX.json'
    require(len(json.loads(repos[probepath])) == 8, 'prior privacy expectation count changed')
    prior63 = sha_ledger(pkg['PRIOR-LOCAL-B63-STAGE-SHA256.txt']); require(len(prior63) == 63 and H(pkg['PRIOR-LOCAL-B63-STAGE-SHA256.txt']) == 'e2dff2f182c3bb4d4e81fa64448e2e7204a10df9eaa2487b9e3e987172516753', 'prior local source ledger')
    diff = {n for n,h in prior63.items() if local.get(n)!=h}; require(diff == {'capture-guard/package.blood','capture-guard/local_h2_owner.blood','capture-guard/local_h2_phase_glue.blood'} and set(local)-set(prior63) == {'capture-guard/local_h2_handshake_owner.blood','capture-guard/local_h2_handshake_owner_tests.blood'}, 'unexpected local overlay scope')
    old_bodies = {}
    for row in json.loads(pkg['REFERENCE-ONLY-REPLACED-BASE-SOURCES.json']):
        p = row['prior_stage_path']; b = pkg[row['source_path']]
        require(p in diff and p not in old_bodies and len(b)==row['bytes'] and H(b)==row['sha256']==prior63[p] and G(b)==row['git_blob'], 'reference-only base source mismatch')
        old_bodies[p] = b
    require(set(old_bodies) == diff, 'base source comparison roster')
    original_lower=old_bodies['capture-guard/local_h2_owner.blood']; new_lower=complete['LOCAL-FIXTURE']['capture-guard/local_h2_owner.blood'];
    # Byte-identical core spans already independently scoped by source60 review.
    for start,end in [(b'priv fn h2_owner_flush_counted(',b'priv fn h2_len('),(b'priv fn h2_len(',b'priv fn h2_control_counted('),(b'priv fn h2_control_counted(',b'// Verify actual generated DATA wire'),(b'priv fn h2_varint(',b'// Consume at most one complete'),(b'// Independent fixture peer.',None)]:
        brace = lambda data: data[data.index(start):data.index(end,data.index(start)) if end else len(data)]
        require(brace(original_lower)==brace(new_lower), 'old actual transport guard span changed')
    for marker in (b'std.sys.Net.send_from',b'std.sys.Net.recv_upto',b'std.sys.Net.connect(',b'std.sys.Net.listen(',b'std.sys.Net.accept_nonblocking('):
        require(new_lower.count(marker)==original_lower.count(marker), 'new Net syscall site')
    require(complete['PURE-FIXTURE']['pure/capture-guard/meter_private.blood'] == complete['LOCAL-FIXTURE']['capture-guard/meter_private.blood'], 'meter source fork')
    # Exact prior restricted pure framing projection and five original spans.
    projection=json.loads(pkg['PROJECTION-SOURCE-PINS.json']); result={}; body = complete['LOCAL-FIXTURE']
    for row in projection['projection_files_including_license']:
        name = row['path']; b = body['pkg/'+('FRAMING-PROJECTION-LICENSE' if name=='LICENSE' else name)]; origin=row['origin']
        require(H(b)==row['sha256'] and len(b)==row['bytes'] and name not in result, 'projection identity mismatch')
        result[name]=H(b)
        if origin['origin'] in ('whole original MIT license','whole exact original source file'):
            require(b==repos[origin['path']] and H(b)==origin['sha256'], 'projection whole-file provenance mismatch')
        if 'spans' in origin:
            count=0; last=97
            for q in origin['spans']:
                raw=repos[q['source']]; a,z=q['source_offset_start'],q['source_offset_end_exclusive']; x,y=q['projection_offset_start'],q['projection_offset_end_exclusive']
                require(H(raw)==q['whole_source_sha256'] and 0<=a<z<=len(raw) and x==last and 0<=x<y<=len(b) and z-a==y-x==q['span_bytes'], 'projection span bounds/identity')
                require(raw[a:z]==b[x:y] and H(raw[a:z])==q['span_sha256'], 'projection exact source span mismatch'); last=y;count+=1
            require(count==5 and last==len(b), 'projection span inventory mismatch')
    require(len(result)==23 and H(render(result))==projection['source_ledger_sha256']=='3284ef74fc35020021fb4cad46df566353925e2bd0b30f9ff9713ae39d9ccf28', 'restricted projection ledger')
    oldpure_receipt='blood-port/tn10-guard-offline-verification/future-tn10-pure-guard-runtime-14/package/ACTUAL-PURE-RECEIPT.json'
    old=json.loads(repos[oldpure_receipt]);require(old['actual_native_all_groups_passed']==26 and old['actual_vm_selected_groups_passed']==12 and old['privacy_all_probes_verified'] is False,'historical privacy state drift')
    return {'status':'SOURCE_ONLY_CLOSURE_MATCH_NO_ACTUAL_STAGE_OR_RUNTIME','package_manifest_sha256':H(manifest),'repository_source_pins':len(repos),'original_rust_reference_pins':len(seen),'exact_original_projection_files':len(result),'exact_root_source_payloads':len(consumed_payloads),'pure_files':len(pure),'local_files':len(local),'pure_named_groups':45,'local_named_groups':49,'original_privacy_gate_complete':False,'actual_new_compiler_or_tests':False,'actual_source_stage_materialized':False,'actual_socket_or_current_authority':False}


if __name__ == '__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('--repo-root', required=True, type=Path)
    args.add_argument('--rust-reference-root', required=True, type=Path)
    args.add_argument('--manifest-sha256', required=True)
    a=args.parse_args()
    print(json.dumps(verify(a.repo_root,a.rust_reference_root,a.manifest_sha256),sort_keys=True))
