from pathlib import Path
import sys,re,subprocess
H=Path(__file__).resolve().parent;d=Path(sys.argv[1]);engine=sys.argv[2]
src=(H.parent/'archive-continuous-pruning-full/source-fixture.blood.native').read_text()
n=5000 if engine in ('native','check') else 0
if n==0:raise SystemExit(0)
functions=re.findall(r'^fn src\d+\(\)->kaspa.archive_context.SourceBlock.*?$',src,re.M)
assert len(functions)==5000
text='namespace kaspa.full_archive_joint\n'+'\n'.join(functions[:n])+'\n'
for start in range(0,n,64):
 text+=f'fn fixture_part{start//64}()->Vec<kaspa.archive_context.SourceBlock>{{let v:Vec<kaspa.archive_context.SourceBlock>=[];'+''.join(f'v.push(src{i}())\n'for i in range(start+1,min(start+64,n)+1))+'v}\n'
text+='fn fixture()->Vec<kaspa.archive_context.SourceBlock>{let v:Vec<kaspa.archive_context.SourceBlock>=[];'+''.join(f'for x in fixture_part{i}(){{v.push(x.clone())}};'for i in range((n+63)//64))+'v}\n'
(d/'joint/fixture_support_tests.blood').write_text(text)
