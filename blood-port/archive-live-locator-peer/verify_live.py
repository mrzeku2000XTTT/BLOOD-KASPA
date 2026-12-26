#!/usr/bin/env python3
"""Reuse exact prior same-running archive reader harness with locator cases.
Only expected fixture counts, terminal phase and independently measured
locator receipt fields change; actual transport and disk checks unchanged."""
from pathlib import Path
import hashlib,sys
D=Path(__file__).resolve().parent;P=D.parent
p=P/'archive-live-on-demand-peer/verify_live.py';s=p.read_text()
def replace(a,b):
 global s
 assert s.count(a)==1,a;s=s.replace(a,b)
replace("rejected='true'if a['status']else'false'","rejected='true'if a['status']else'false';idle='false'if name=='locator-during-header-phase'else'true'")
replace('pong=true rejected={rejected} idle=true requests=', 'pong=true rejected={rejected} idle={idle} requests=')
replace("assert sr==req and ss==res and (not a['status']or res==[])","assert sr==req and ss==res and len(res)==sum(x['direction']=='recv'for x in a['events'])")
replace('actual_transactions=ntxs,exact_native_sender_receiver_raw=True','actual_transactions=ntxs,score_locators=sum(x["direction"]=="recv" and x["field"]==5 for x in a["events"]),selected_locators=sum(x["direction"]=="recv" and x["field"]==54 for x in a["events"]),score_hash_count=sum(x["count"]for x in a["events"]if x["direction"]=="recv"and x["field"]==5),selected_hash_count=sum(x["count"]for x in a["events"]if x["direction"]=="recv"and x["field"]==54),exact_native_sender_receiver_raw=True')
replace("assert result[0]['actual_header_rows']==121 and result[0]['actual_blocks']==4 and all(x['actual_responses']==0 for x in result[1:])","assert result[0]['actual_header_rows']==6 and result[0]['actual_blocks']==1 and result[0]['score_locators']==5 and result[0]['selected_locators']==7 and result[0]['actual_requests']==15 and result[0]['actual_responses']==15 and all(x['actual_responses']==(1 if x['case'] in ('repeated-route','locator-during-header-phase') else 0) for x in result[1:])")
replace("scope='Actual isolated native on-demand read from same-running verified original archive state; no current or public peer'","scope='Actual isolated native score and selected-chain locators from same-running verified original archive state, plus header/block ancestry read; no current or public peer'")
replace('cases=all_actual,current_admission=False','cases=all_actual,score_locators=j["score_locators"],selected_locators=j["selected_locators"],current_admission=False')
replace('cases=result,proof_hashes=ph','cases=result,score_locators=j["score_locators"],selected_locators=j["selected_locators"],proof_hashes=ph')
g={'__name__':'archived_locator_native_harness','__file__':str(D/'verify_live.py')};exec(compile(s,str(p),'exec'),g)
if __name__=='__main__':g['main']()
