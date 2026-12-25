"""Use the original expected DAG JSONs, without embedding expected outputs in Blood."""
import json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
exe=Path(sys.argv[1]).resolve()
work=(1<<256)//((182835<<208)+1)
def csv(xs):return ','.join(map(str,xs)) or '-'
total=0
for p in sorted((root/'testing/integration/testdata/dags').glob('dag*.json')):
    d=json.loads(p.read_text());ids=[d['GenesisID']]+[x['ID'] for x in d['Blocks']]
    index={v:i for i,v in enumerate(ids)}
    offsets=[0,0];edges=[]
    for b in d['Blocks']:
        edges.extend(index[x] for x in b['Parents']);offsets.append(len(edges))
    hashes=b''.join(x.encode().ljust(32,b'\0') for x in ids)
    works=work.to_bytes(24,'little')*len(ids)
    spec=' '.join((str(d['K']),str(len(ids)),csv(offsets),csv(edges),hashes.hex(),works.hex()))
    r=subprocess.run([str(exe),'color-dag'],input=(spec+'\n').encode(),capture_output=True,timeout=30)
    assert r.returncode==0,(p,r.stderr)
    rows=[x.split(' ') for x in r.stdout.decode().splitlines()]
    assert len(rows)==len(ids)
    assert rows[0]==[str(len(ids)),'0',bytes(24).hex(),'-','-']
    for i,b in enumerate(d['Blocks'],1):
        score=b['ExpectedScore']
        want=[str(index[b['ExpectedSelectedParent']]),str(score),(score*work).to_bytes(24,'little').hex(),csv(index[x] for x in b['ExpectedBlues']),csv(index[x] for x in b['ExpectedReds'])]
        assert rows[i]==want,(p,b['ID'],rows[i],want)
    total+=len(d['Blocks'])
    print(p.name,len(d['Blocks']),'blocks verified')
print('PASS:',total,'original GHOSTDAG non-genesis blocks and six genesis rows via native CLI.')
r=subprocess.run([str(exe),'color-dag'],input=b'0 1 0,0 - 00 00\n',capture_output=True);assert r.returncode==2
