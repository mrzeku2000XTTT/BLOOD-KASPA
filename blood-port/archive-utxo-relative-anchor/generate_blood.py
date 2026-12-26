from pathlib import Path
import json,argparse
H=Path(__file__).resolve().parent
v=lambda x:'['+','.join(map(str,x))+']';h=lambda x:v(bytes.fromhex(x))
def emit(write):
 f=json.load(open(H/'FIXTURES.json'));r=json.load(open(H/'RUST-REFERENCE.json'));s=['namespace kaspa.archive_relative_anchor','priv struct Pin{wire:Vec<u8>,digest:Vec<u8>,count:u64}',f'priv fn header_pin()->Vec<u8>{{{h(f["header_sha256"])}}}','priv fn expected_anchor(row:u64)->Option<Pin>{']
 for x in f['state_witnesses']:s.append(f'if row=={x["row"]}{{return .Some(Pin{{wire:{h(x["wire"])},digest:{h(x["state"])},count:{x["count"]}}})}}')
 s+=['.None','}'];pins='\n'.join(s)+'\n';s=['namespace kaspa.archive_relative_anchor','priv struct TestCase{old:u64,next:u64,split:u64,reverse:Vec<u64>,forward:Vec<u64>,omit:Vec<u64>,missing:Option<u64>,direction:Option<Direction>,checked:Vec<u64>,diff:Vec<u8>,add:u64,remove:u64}','priv fn cases()->Vec<TestCase>{[']
 for x,y in zip(f['cases'],r['cases']):
  miss=x['missing'];drops=x["omitted"];missing='.None'if miss is None else f'.Some({miss})';dire='.None'if miss is None else f'.Some(.{x["direction"]})';checked=y['calls'] if miss is None else y['calls'][:-1];s.append(f'TestCase{{old:{x["from_row"]},next:{x["to_row"]},split:{x["split"]},reverse:{v(x["reverse"])},forward:{v(x["forward"])},omit:{v(drops)},missing:{missing},direction:{dire},checked:{v(checked)},diff:{h(x["aggregate"]) if miss is None else "[]"},add:{x["add"]},remove:{x["remove"]}}},')
 s+= [']}','priv struct TestEdge{parent:u64,child:u64,add:u64,remove:u64,pin:Vec<u8>}','priv fn edges()->Vec<TestEdge>{[']
 for x in f['edges']:s.append(f'TestEdge{{parent:{x["parent"]},child:{x["child"]},add:{x["add"]},remove:{x["remove"]},pin:{h(x["digest"])}}},')
 s+= [']}'];test='\n'.join(s)+'\n'
 for n,t in [('pins.blood',pins),('vectors_tests.blood',test)]:
  p=H/n
  if write:p.write_text(t)
  else:assert p.read_text()==t
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--write',action='store_true');emit(p.parse_args().write)
