from pathlib import Path
import argparse,hashlib,json
H=Path(__file__).resolve().parent;P=H.parent;sha=lambda b:hashlib.sha256(b).hexdigest()
def gen(report,write=False):
 r=json.load(open(report));f=json.load(open(H/'RUST-REFERENCE.json'));assert {k:v for k,v in f.items()if k!='observed_binary_sha256'}=={k:v for k,v in r.items()if k!='observed_binary_sha256'};assert r['deterministic_original_repeat'] and not r['actual_db_write'] and not r['current_admission'];assert len(r['body_cases'])==18 and len(r['virtual_cases'])==11
 hx=lambda h:list(bytes.fromhex(h));p=json.load(open(P/'archive-official-order-ibd-preparation/FIXTURES.json'))['pins'];pins='namespace kaspa.retention_schedule\n'+''.join(f'priv fn {name}()->Vec<u8>{{{hx(p[key])}}}\n'for name,key in [('source_pin','source'),('header_pin','header_source'),('authority_pin','authority')]);out=['namespace kaspa.retention_schedule','priv struct RefBody{p:u64,high:u64,cut:u64,mode:Mode,gate:Gate,ordinary:Vec<u64>,trusted:Vec<u64>,queue:Vec<u64>,digest:Vec<u8>}','priv fn original_body()->Vec<RefBody>{[']
 modes=['Fresh','Resume','Done','DisqualifiedPrefix','GapHigh','TrustedMissing','MissingHeader'];gates=['ModelReady','TrustedRestoreFirst','MissingHeaderContext','NonMonotone']
 for x in r['body_cases']:out.append(f"RefBody{{p:{x['point']},high:{x['high']},cut:{x['cutoff']},mode:.{modes[x['mode']]},gate:.{gates[x['gate']]},ordinary:{x['original_missing']},trusted:{x['trusted_restore']},queue:{x['queue']},digest:{hx(x['queue_digest'])if x['queue_digest']else[]}}},")
 out.append(']}');out.append('priv struct RefVirtual{p:u64,old:u64,next:u64,mode:VirtualMode,split:Option<u64>,end:u64,miss:Option<u64>,reverse:Vec<u64>,reuse:Vec<u64>,validate:Vec<u64>,dq:Vec<u64>}');out.append('priv fn original_virtual()->Vec<RefVirtual>{[');vm=['Forward','KnownDisqualified','RejectFirst','ReuseFirst','MissingReverse'];opt=lambda x:'.None'if x==65535 else f'.Some({x}u64)'
 for x in r['virtual_cases']:out.append(f"RefVirtual{{p:{x['point']},old:{x['from_row']},next:{x['to_row']},mode:.{vm[x['mode']]},split:{opt(x['split'])},end:{x['endpoint']},miss:{opt(x['missing_reverse'])},reverse:{x['reverse']},reuse:{x['reused']},validate:{x['validate']},dq:{x['disqualified']}}},")
 out.append(']}');out.append('priv struct RefGeometry{p:u64,high:u64,needed:Vec<u64>,external:Vec<u64>,trusted:Vec<u64>}');out.append('priv fn original_geometry()->Vec<RefGeometry>{[')
 for x in r['header_geometry']:out.append(f"RefGeometry{{p:{x['point']},high:{x['high']},needed:{x['needed']},external:{x['external']},trusted:{x['trusted']}}},")
 out.append(']}');z='\n'.join(out)+'\n'
 for n,s in [('pins.blood',pins),('reference_vectors_tests.blood',z)]:
  q=H/n
  if write:q.write_text(s)
  else:assert q.read_text()==s
 print('exact original vectors',sha(z.encode()),flush=True)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--report',type=Path,required=True);a.add_argument('--write',action='store_true');p=a.parse_args();gen(p.report,p.write)
