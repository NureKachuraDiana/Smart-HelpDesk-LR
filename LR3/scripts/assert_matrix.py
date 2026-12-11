"""Enforce the expected controlled-mutation outcomes in reproducible experiment."""
import json
from pathlib import Path

p=Path(__file__).resolve().parents[1]/'reports/lr3'
matrix=json.loads((p/'matrix-run-results.json').read_text(encoding='utf-8'))
results={(r['version'],r['suite']):r['exit_code'] for r in matrix}
expected={
 ('R0','T0'):0,('R0','T1'):0,
 ('M1','T0'):1,('M1','T1'):1,
 ('M2','T0'):0,('M2','T1'):1,
 ('M3','T0'):0,('M3','T1'):1,
 ('M1-fixed','T0'):0,('M1-fixed','T1'):0,
 ('M3-fixed','T0'):0,('M3-fixed','T1'):0,
}
for case, expected_code in expected.items():
 actual=results.get(case)
 assert actual==expected_code, f'{case}: expected exit {expected_code}, got {actual}'
print('All 12 expected pytest exit codes match mutation matrix.')
api=json.loads((p/'mutation-control.json').read_text(encoding='utf-8'))
assert api['R0']['M1_closed_to_open']=={'PATCH_http':409,'GET_status':'CLOSED'}
assert api['M1']['M1_closed_to_open']=={'PATCH_http':200,'GET_status':'OPEN'}
assert api['M1-fixed']['M1_closed_to_open']==api['R0']['M1_closed_to_open']
assert api['R0']['M2_mixed_patch']['GET_after']=={'priority':'medium','assignee_id':1}
assert api['M2']['M2_mixed_patch']['PATCH_http']==422
assert api['M2']['M2_mixed_patch']['GET_after']=={'priority':'high','assignee_id':1}
assert api['R0']['M3_title_apostrophe']['GET_title']=="O'Brien"
assert api['M3']['M3_title_apostrophe']['exception']=='OperationalError'
assert api['M3-fixed']['M3_title_apostrophe']['GET_title']=="O'Brien"
print('All controlled API symptom / fix proofs match expected values.')
