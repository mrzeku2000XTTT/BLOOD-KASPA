#!/usr/bin/env python3
"""Rebuild raw original joint physical fixture from existing independent oracle.
Only targeted original 803-row Python source reconstruction, not full Blood
5000 replay. No typed runtime authority or current state.
"""
from pathlib import Path
import argparse,base64,gzip,hashlib,json,runpy,sys
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;P=H.parent;O=P/'archive-full-selected-chain-regression-oracle'
sha=lambda b:hashlib.sha256(b).hexdigest()
digest=lambda b:hashlib.sha256(b).digest()
def build():
    receipt_path=O/'source-receipt.json.gz.b64';receipt=json.loads(gzip.decompress(base64.b64decode(receipt_path.read_bytes())))
    env=runpy.run_path(str(O/'generate.py'),run_name='raw_joint_fixture_export')
    states,stats=env['reconstruct'](P.parent);assert stats==receipt['root_reconstruction']
    objects={};gens=[];old_groups=None;prev_state=bytes(32);prev_joint=bytes(32)
    def install(name,obj):
        assert name not in objects or objects[name]==obj
        objects[name]=obj
    for step,c in enumerate(receipt['checkpoints']):
        x=states[c['row']];assert all(x[k]==c[k]for k in ('row','id','root','sequence','state_digest','path_digest','count','selected'))
        maps=env['partition_maps']([bytes.fromhex(i)for i in x['selected_ids']])
        utxo=env['part_utxo'](x['rows']);groups=(utxo,maps);order=[]
        for j,(tag,pages)in enumerate((('shard-',c['utxo_pages']),('chain-page-',c['map_pages']))):
            for k,pin in enumerate(pages):
                if not pin['changed']:
                    assert old_groups is not None and old_groups[j][k]==groups[j][k]
                    assert tag+pin['object_sha256'] in objects
                    continue
                prior=groups[j][k]if step==0 else old_groups[j][k]
                image,obj=env['image_and_object'](prior,groups[j][k],pin['revision'],step==0)
                assert sha(obj)==pin['object_sha256'] and sha(image)==pin['image_sha256'] and len(obj)==pin['object_bytes'] and len(image)==pin['image_bytes']
                assert len(groups[j][k])==pin['count']
                name=tag+sha(obj);install(name,obj);order.append(name)
            if j==0:
                raw=env['manifest'](step,x,prev_state,c['utxo_pages'])
                assert len(raw)==3136 and sha(raw)==c['utxo_manifest_sha256']
                name='manifest-'+sha(raw);install(name,raw);order.append(name)
        m=env['chain_manifest'](step,x,digest(raw),bytes.fromhex(x['state_digest']),bytes.fromhex(x['path_digest']),prev_joint,c['map_pages'])
        assert len(m)==5008 and sha(m)==c['joint_generation']
        name='chain-manifest-'+sha(m);install(name,m);order.append(name)
        gens.append(dict(step=step,row=c['row'],count=c['count'],root=c['root'],sequence=c['sequence'],previous=c['joint_previous'],
          joint=c['joint_generation'],state=c['utxo_manifest_sha256'],stage_order=order,all_objects_so_far=sorted(objects),changed_map=c['changed_map_pages'],changed_utxo=c['changed_utxo_pages']))
        prev_state=digest(raw);prev_joint=digest(m);old_groups=groups
    return dict(scope='exact independent original archive raw physical lab only, no typed or current authority',source_oracle_sha256=sha(receipt_path.read_bytes()),source_generator_sha256=sha((O/'generate.py').read_bytes()),
        original_archive=receipt['source_sha256'],original_full_source=receipt['full_source_sha256'],route=receipt['route'],targeted_original_rows=803,
        generations=gens,objects={n:sha(b) for n,b in sorted(objects.items())},total_unique_objects=len(objects)),objects
def main():
    p=argparse.ArgumentParser();p.add_argument('--emit',type=Path);p.add_argument('--check',action='store_true');a=p.parse_args()
    report,objects=build();s=json.dumps(report,indent=2,sort_keys=True)+'\n'
    if a.check:assert (H/'oracle.json').read_text()==s
    else:(H/'oracle.json').write_text(s)
    if a.emit:
        a.emit.mkdir(parents=True)
        for n,b in objects.items():(a.emit/('oracle-'+n)).write_bytes(b)
    print('exact original raw physical fixture',report['total_unique_objects'],'objects/six generations',flush=True)
if __name__=='__main__':main()
