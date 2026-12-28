"""Source-only stricter malformed gRPC receipt evidence; no compiler/listener/transport."""
from pathlib import Path
import hashlib,ast,difflib,re,json
H=Path(__file__).resolve().parent;P=H.parent/'node-configured-daa-idle-composed38'
sha=lambda b:hashlib.sha256(b).hexdigest()
def pin(p,h):
    assert p.is_file() and not p.is_symlink(),p
    b=p.read_bytes();assert sha(b)==h,p;return b
def replace(s,a,b):
    assert s.count(a)==1,a;return s.replace(a,b,1)
def ledger(b):
    rows=[l.split('  ',1)for l in b.decode().splitlines()]
    assert len(rows)==len({n for h,n in rows});return {n:h for h,n in rows}
prior='19d85386bbbf9db934c6f29233a0b1f2f91f0c70eee9fecf256dd0f830857c9d'
for n,h in ledger(pin(P/'PACKAGE-SHA256.txt',prior)).items():pin(P/n,h)
pure='70d8808eb543749aad89097c6f6227e01f3c3dd9a1cd7cbaae94914c4b8626e4'
native='712f562fc5cca1afdab5cb77df46bb9075e5c1699b44c5d9570699433daa8b79'
p=ledger(pin(P/'COMPOSED-PURE-SHA256.txt',pure));n=ledger(pin(P/'COMPOSED-NATIVE-SHA256.txt',native))
assert len(p)==475 and len(n)==476
assert {k:v for k,v in n.items()if k!='dual/timing_native_tests.blood'}==p
old=pin(P/'overlay/verify.py','eb8fcc2decfd771d601cce1e8484a1d4326937b9861834ac2516955c0ae75fe7').decode()
v=replace(old,'''def sha(x):return hashlib.sha256(x).hexdigest()
def main():''','''def sha(x):return hashlib.sha256(x).hexdigest()
def strict_single_status3(raw):
 # curl's dump-header includes both response headers and trailers.
 # Count all grpc-status field names, including malformed whitespace,
 # and require one canonical field line with numeric status exactly 3.
 status_rows=[]
 for line in raw.splitlines():
  key,sep,_=line.partition(b':')
  if sep and key.strip(b' \\t').lower()==b'grpc-status':status_rows.append(line)
 return len(status_rows)==1 and re.fullmatch(rb'(?i)grpc-status:[ \\t]*3[ \\t]*',status_rows[0]) is not None
def main():''')
v=replace(v,''' missing_envelopes={'missing-id-nonzero':'a80601','missing-id-zero':'a80600'}
 def exchange''',''' missing_envelopes={'missing-id-nonzero':'a80601','missing-id-zero':'a80600'}
 def missing_method_query(rp,name,payload):
  assert payload in missing_envelopes.values()
  h=home/(name+'.headers');o=home/(name+'.response');q=home/(name+'.request')
  assert all(not x.exists() and not x.is_symlink()for x in (h,o,q))
  _,reply,digest=dual.query(env,home,rp,name,[payload],3)
  # Preserve pinned original query checks, and independently refuse duplicate
  # or contradictory status rows and anything in the decoded response body.
  assert all(x.is_file() and not x.is_symlink()for x in (h,o,q))
  assert 0<h.stat().st_size<=8192 and strict_single_status3(h.read_bytes())
  assert reply==[] and digest==sha(b'') and o.stat().st_size==0
  return reply,digest
 def exchange''')
v=replace(v,"_,idle,_=dual.query(env,home,rp,'prepeer-'+prepeer,[missing_envelopes[prepeer]],3)","idle,_=missing_method_query(rp,'prepeer-'+version+'-'+prepeer,missing_envelopes[prepeer])")
v=replace(v,"_,reply,digest=dual.query(env,home,rp,'active-'+version+'-'+active_missing,[missing_envelopes[active_missing]],3)","reply,digest=missing_method_query(rp,'active-'+version+'-'+active_missing,missing_envelopes[active_missing])")
# More explicit receipt observations for just the eight added missing method rows.
assert v.count("grpc_status=3,response_messages=0,pong=True,subsequent_fixed_replies=")==2
v=v.replace("grpc_status=3,response_messages=0,pong=True,subsequent_fixed_replies=","grpc_status=3,grpc_status_line_count=1,response_messages=0,response_bytes=0,pong=True,subsequent_fixed_replies=")
tree=ast.parse(v)
assert sum(isinstance(node,ast.FunctionDef)and node.name=='strict_single_status3'for node in tree.body)==1
digest=sha(v.encode());wrapper=pin(P/'verify_composed_pinned_listener.py','e1173fd0055480dd828a2f84f27ac44e1ba784e6f422a003dc4180985a181ae8').decode()
wrapper=replace(wrapper,"assert sha(patched)=='eb8fcc2decfd771d601cce1e8484a1d4326937b9861834ac2516955c0ae75fe7'",f"assert sha(patched)=='{digest}'")
ast.parse(wrapper)
patch=''.join(difflib.unified_diff(old.splitlines(True),v.splitlines(True),'a/verify.py','b/verify.py'))
# Only this pure parser function can be exercised on synthetic strings.
# Do not import/execute the rest of the verifier.
fn=next(node for node in tree.body if isinstance(node,ast.FunctionDef)and node.name=='strict_single_status3')
ns={'re':re};exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'<pure-header-framing>','exec'),ns)
parse=ns['strict_single_status3']
synthetic=[
 ('single-trailer',b'HTTP/2 200\r\ncontent-type: application/grpc\r\n\r\ngrpc-status: 3\r\n',True),
 ('single-header',b'HTTP/2 200\r\ngrpc-status:3\r\n\r\n',True),
 ('case-and-ows',b'HTTP/2 200\r\nGrpc-Status:\t3 \t\r\n',True),
 ('wrong-code',b'grpc-status: 12\r\n',False),
 ('missing',b'HTTP/2 200\r\ncontent-type: application/grpc\r\n',False),
 ('duplicate-identical',b'grpc-status: 3\r\ngrpc-status: 3\r\n',False),
 ('contradictory',b'grpc-status: 3\r\ngrpc-status: 12\r\n',False),
 ('contradictory-reversed-case',b'Grpc-Status: 12\r\ngrpc-status: 3\r\n',False),
 ('contradictory-whitespace-name',b'grpc-status: 3\r\n grpc-status : 12\r\n',False),
 ('leading-name-whitespace',b' grpc-status: 3\r\n',False),
 ('combined-values',b'grpc-status: 3, 12\r\n',False),
 ('wrong-numeric-spelling',b'grpc-status: 03\r\n',False),
 ('extra-text',b'grpc-status: 3 refusal\r\n',False),
 ('details-not-status',b'grpc-status-details-bin: abc\r\n',False),
 ('details-and-one-status',b'grpc-status-details-bin: abc\r\ngrpc-status: 3\r\n',True),
]
for label,s,want in synthetic:assert parse(s)==want,label
assert 'missing_method_query' in v and v.count('grpc_status_line_count=1,response_messages=0,response_bytes=0')==2
(H/'STRICT-MISSING-VERIFIER.diff').write_text(patch)
(H/'verify_composed_strict_pinned_listener.py').write_text(wrapper)
(H/'verify.py').write_text(v)
(H/'EVIDENCE-PINS.json').write_text(json.dumps(dict(status='SOURCE_ONLY_HARNESS_CORRECTION',prior_packet_sha256=prior,pure_ledger_sha256=pure,native_ledger_sha256=native,production_changes=0,new_blood_files=0,previous_composed_verifier_sha256=sha(old.encode()),strict_composed_verifier_sha256=digest,strict_wrapper_sha256=sha(wrapper.encode()),proposed_missing_status_rows=1,proposed_missing_status=3,proposed_missing_response_frames=0,proposed_missing_response_bytes=0,distinct_request_evidence_per_version_phase_id=True,synthetic_header_parser_cases=len(synthetic),synthetic_header_parser_passed=len(synthetic),synthetic_only=True,actual_http_or_grpc_tests=0,compiler_run=False,public_network=False,current_admission=False,hard_wall_deadline_claim=False),indent=2)+'\n')
print((H/'EVIDENCE-PINS.json').read_text())
