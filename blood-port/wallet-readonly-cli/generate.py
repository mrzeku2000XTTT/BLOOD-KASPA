#!/usr/bin/env python3
"""Stage prior exact public source fixtures; derive independent watch balance
oracles for existing historical disk generations. No network or signing."""
from pathlib import Path
import argparse,json,hashlib,runpy,re,sys
H=Path(__file__).resolve().parent;P=H.parent;ROOT=P.parent
sys.dont_write_bytecode=True
wallet=runpy.run_path(str(P/'wallet-readonly-context/generate_vectors.py'),run_name='wallet_oracle')
sha=wallet['sha'];addr=wallet['addr'];balance=wallet['balances']
def read(path,want=None):
    v=path.read_bytes()
    if want:assert sha(v)==want,path
    return v
def source(path,want=None):return json.loads(read(path,want))
o=source(P/'historical-indexed-state-replay/source-receipt.json','67c5e580fe55a943ca97bfb64addc67b0dfb42d920832b5db5a44c6c78d6bd53')
disk=source(P/'archive-indexed-persistent-state/oracle.json')
native=source(P/'tn10-native-node/fixture-manifest.json')
sdk=source(P/'wallet/fixtures/sdk-v2.3.0-addresses.json','c21300a52d54b5297a347c090067fe9f03b3f066589ef217088329d9326cfdce')
blank=next(r['address']for r in sdk if r['prefix']=='kaspadev'and r['version']==0 and r['payloadHex']=='00'*32)
testaddr=next(r['address']for r in sdk if r['prefix']=='kaspatest'and r['version']==0 and r['payloadHex']=='00'*32)
state=[]
for row in [4996,5000]:
    a=o['actual_children'][str(row)];r=a['rows'];scripts={x['script']for x in r}
    assert len(scripts)==1 and all(x['version']==0 for x in r)
    script=bytes.fromhex(next(iter(scripts)));assert len(script)==34 and script[0]==32 and script[-1]==0xac
    address=addr('kaspadev',0,script[1:-1]);assert address.startswith('kaspadev:')
    d=next(x for x in disk['generations'] if x['row']==row)
    assert d['root']==a['root'] and d['id']==a['header'] and d['count']==a['row_count']==len(r)
    b=balance(r,a['pov'],50,100,10)
    assert b['mature_utxo_count']+b['pending_utxo_count']+b['stasis_utxo_count']==len(r)
    assert b['mature']+b['pending']+b['stasis_amount_diagnostic']==sum(x['value']for x in r)
    state.append(dict(row=row,daa=a['pov'],id=d['id'],root=d['root'],sequence=d['sequence'],count=d['count'],
        active_digest=d['manifest'],revision=d['revision'],address=address,absent_address=blank,balance=b))
refs={x:sha(read(ROOT/x))for x in ['wallet/core/src/utxo/settings.rs','wallet/core/src/utxo/reference.rs',
 'wallet/core/src/utxo/context.rs','wallet/core/src/utxo/balance.rs','wallet/core/src/utils.rs','crypto/txscript/src/standard.rs']}
manifest=dict(references=refs,sdk_original_sha256=sha(read(P/'wallet/fixtures/sdk-v2.3.0-addresses.json')),
 archive_source_receipt_sha256=sha(read(P/'historical-indexed-state-replay/source-receipt.json')),
 indexed_disk_oracle_sha256=sha(read(P/'archive-indexed-persistent-state/oracle.json')),
 native_node_manifest_sha256=sha(read(P/'tn10-native-node/fixture-manifest.json')),
 native_node_genesis=native['genesis'],native_node_empty_root=native['empty_utxo_root'],
 native_node_markers={k:native['markers'][k]for k in ['init_stopped','ingest_stopped']},
 later_generation=native['generation6'],later_target=native['target'],tn10_watch=testaddr,archive=state)
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--emit',type=Path);p.add_argument('--native-fixture',type=Path);args=p.parse_args()
text=json.dumps(manifest,indent=2)+'\n';m=H/'fixture-manifest.json'
if args.check:assert m.read_text()==text
else:m.write_text(text)
if args.emit:
    assert args.native_fixture
    # Reuse actual isolated prior captured generation fixture source. All
    # private helpers remain private, and only exact listed functions copied.
    prior=args.native_fixture.read_text()
    names=['unhex','initial8_source','initial8_rows','expanded78_source','expanded78_rows','expanded678_source','expanded678_rows','actual_capture','capture_pin','proof_pin']
    t='namespace kaspa.wallet_cli\n'
    for n in names:t+=next(l for l in prior.splitlines()if l.startswith('priv fn '+n+'('))+'\n'
    hist=P/'historical-indexed-state-replay'
    basic=(hist/'basic_tests.blood').read_text();helpers=basic[basic.index('fn hex_bytes'):basic.index('test "packed')]
    diag=(hist/'public_diagnostic_tests.blood').read_text()
    full=read(hist/'native-full-tests.blood.native','483d1da6f584ed846c54fce5e752ded879065b8c1136c743ae707e57349428c5').decode()
    wanted=[l for l in (diag+'\n'+full).splitlines()if re.match(r'^fn archived_(499[1-6]|5000)\(',l)]
    assert len(wanted)==7
    seed=full[full.index('fn seed_4994('):full.index('fn verify_child_691(')]
    arch='namespace kaspa.wallet_cli\n'+helpers+'\n'+'\n'.join(wanted)+'\n'+seed
    arch=arch.replace('ArchiveBlock','kaspa.historical_indexed.ArchiveBlock')
    arch=re.sub(r'^fn ','priv fn ',arch,flags=re.M)
    args.emit.mkdir(parents=True,exist_ok=True)
    (args.emit/'current_fixture.blood').write_text(t);(args.emit/'archive_fixture.blood').write_text(arch)
print("Verified exact independent archive-watch balances and original sealed native node fixture references",sha(text.encode()))
