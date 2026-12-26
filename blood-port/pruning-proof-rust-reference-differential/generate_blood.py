#!/usr/bin/env python3
from pathlib import Path
import argparse
from run_reference import compare,load
H=Path(__file__).resolve().parent
def hx(v):return 'unhex(b"'+v+'")'
def work(n):return hx(n.to_bytes(24,'big').hex())
def generate(stage):
 report,_=compare(stage);_,_,prior=load()
 s='''namespace kaspa.scalable_proof
test "actual original Rust compact descriptor and MLS comparison"{
    provide {std.sys.Host}{
        let data=std.sys.Fs.read("archive-source.bin")?
        let .Ok(s)=open_archive(data,unhex(b"27a1673fe21f4bb2a01d1c04745a28d48737b0291a0ce3f47992eadd532c70a2")) else{assert false;return}
        let proofs:Vec<ArchivedCompactProof>=[]
        let prev:Option<ArchiveDescriptor>=.None
'''
 for i,x in enumerate(report['descriptors']):
  s+='''        let .Ok(a%d)=build_archive_descriptor(s,%d,%d,prev) else{assert false;return}
        let dr%d=descriptor_report(a%d)
        assert dr%d.digest==%s&&dr%d.references==%d&&dr%d.unique==%d
        let .Ok(p%d)=open_archived_compact_mls(s,a%d) else{assert false;return}
        assert compact_mls_adoption(p%d) is .Err(.Scope)
        proofs.push(p%d);prev=.Some(a%d.clone())
'''%(i,x['point'],x['relay'],i,i,i,hx(x['blood_prior_full_audit_digest']),i,x['references'],i,x['unique'],i,i,i,i,i)
 for i,x in enumerate(report['comparisons']):
  res=['Superior','InsufficientBlueWork','NotEnoughHeaders'][x['result']]
  s+=f'''        let .Ok(m{i})=compare_archived_compact_mls(s,proofs[{x['defender']}],proofs[{x['challenger']}]) else{{assert false;return}}
        assert m{i}.result is .{res} && !m{i}.adoption_allowed && !m{i}.genesis_defender_fallback && m{i}.fallback_level is .None
'''
  if x['detail'] is None:s+=f'        assert m{i}.common is .None\n'
  else:
   v=x['detail'];s+=f'        let .Some(c{i})=m{i}.common else{{assert false;return}}\n        assert c{i}.level=={v["level"]}&&c{i}.common=={v["common"]}&&!c{i}.adoption_allowed\n'
   for k in ['defender_delta','challenger_delta','defender_period','challenger_period','defender_total','challenger_total']:
    s+=f'        assert c{i}.{k}=={work(v[k])}\n'
 s+='''        // Original exact genesis defender special case when no common
        // qualifying level exists (including genesis vs itself).
        let .Ok(g)=build_archive_descriptor(s,0,1,.None) else{assert false;return}
        let .Ok(gp)=open_archived_compact_mls(s,g) else{assert false;return}
        let .Ok(gf)=compare_archived_compact_mls(s,gp,proofs[0]) else{assert false;return}
        assert gf.result is .Superior && gf.common is .None && gf.genesis_defender_fallback && !gf.adoption_allowed
        let .Ok(gr)=compare_archived_compact_mls(s,proofs[0],gp) else{assert false;return}
        assert gr.result is .NotEnoughHeaders && gr.common is .None && !gr.genesis_defender_fallback
        let .Ok(ge)=compare_archived_compact_mls(s,gp,gp) else{assert false;return}
        assert ge.result is .Superior && ge.common is .None && ge.genesis_defender_fallback && !ge.adoption_allowed
    }
}
'''
 return s
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--rust-stage',type=Path,required=True);a.add_argument('--check',action='store_true');x=a.parse_args();t=generate(x.rust_stage);f=H/'native_tests.blood'
 if x.check:assert f.read_text()==t
 else:f.write_text(t)
 print('original Rust compact fixtures unchanged' if x.check else 'generated original Rust compact fixtures')
