"""Optional install into throwaway tn10-unified-candidate-review staged workspace.

Does not modify any source checkout. Prior candidate-review API continues to
report all durable barriers; append the bounded selected-parent context only.
"""
import argparse,hashlib,json,re,shutil
from pathlib import Path
from verify import checked
HERE=Path(__file__).resolve().parent
CANDIDATE='80c76a785a9db95f1fd000fb6c916f7ce9426a7f1220c36c5f0ca48ec7f04d31'
def replace(path,a,b):
 text=path.read_text()
 if text.count(a)!=1:raise ValueError('unexpected integration anchor '+str(path))
 path.write_text(text.replace(a,b))
def install(ws,authority='authority'):
 a=ws/authority
 if hashlib.sha256((a/'authority.blood').read_bytes()).hexdigest()!='17fb409149836a62db78e1607de2c5c6fa5ff2cdb57e781e1f0d4fa98bb698d8':raise ValueError('authority drift')
 candidate=ws/'native-acquire/candidate_review.blood'
 if hashlib.sha256(candidate.read_bytes()).hexdigest()!=CANDIDATE:raise ValueError('candidate review drift')
 dagstate=ws/'dagstate';dagstate.mkdir()
 for rel,name,path in [('dag-reachability-lab/reachability.blood','interval_query.blood',ws/'reachability'),('next-reachability-integration/ancestry.blood','snapshot_ancestor.blood',ws/'ghostdag'),('next-reachability-integration/bridge.blood','index_bridge.blood',dagstate),('dag-state-replay/state.blood','dagstate.blood',dagstate)]:
  if (path/name).exists():raise ValueError('already staged '+name)
  (path/name).write_bytes(checked(rel))
 dep=re.search(r'name:\s*"([^"]+)"',(ws/'reachability/package.blood').read_text())[1]
 (dagstate/'package.blood').write_text('Package {name:"kaspa_dag_state_replay",src:".",caps:[],deps:[Dep{name:"kaspa_ghostdag"},Dep{name:"'+dep+'"}]}\n')
 shutil.copyfile(HERE/'review.blood',a/'dag_context_review.blood')
 f=a/'package.blood';m=f.read_text()
 deps=['kaspa_dag_state_replay','kaspa_order_lab','kaspa_block_work']
 replace(f,'deps:[','deps:['+''.join('Dep{name:"'+x+'"},' for x in deps if '"'+x+'"' not in m))
 f=ws/'workspace.blood';m=f.read_text()
 raw=m.split('members: ',1)[1].split(', toolchain:',1)[0];members=json.loads(raw)
 members.append('dagstate');replace(f,raw,json.dumps(sorted(set(members))))
 replace(candidate,' let .Ok(gate)=kaspa.tn10_node_evidence.catalog_gate',''' let .Ok(dr)=kaspa.tn10_dag_context.review(auth,b,inputs,ix,q.progress.source_pin,id) else{return err("DAG context refused")}
 if dr.candidate!=id||dr.authenticated_target_ancestry.is_some()||dr.authenticated_selected_parent.is_some()||
    dr.authenticated_mergeset_available||dr.live_admission_allowed||dr.missing_parent_status!=missing{return err("DAG authority mismatch")}
 let dsel=if dr.conditional_selected_parent is .Some(sp){quote(sp)}else{"null"}
 let dmembers=if dr.conditional_numeric_members_descending is .Some(ms){hashes(ms)}else{"null"}
 let .Ok(gate)=kaspa.tn10_node_evidence.catalog_gate''')
 replace(candidate,r'\"writeBarriers\":${blockers}',r'\"conditionalSelectedParent\":${dsel},\"conditionalNumericMembersDescending\":${dmembers},\"dagUnresolvedFrontier\":${hashes(dr.unresolved_frontier)},\"authenticatedReachabilityRows\":${dr.authenticated_reachability_rows},\"authenticatedSelectedParent\":null,\"authenticatedMergesetAvailable\":false,\"writeBarriers\":${blockers}')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('workspace',type=Path);a=p.parse_args();install(a.workspace)
