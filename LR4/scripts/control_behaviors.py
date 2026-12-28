"""Independent API observations on R0/M1/M2/M3 and two corrected copies.

All requests use temporary SQLite files. Exception messages are kept short.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'reports' / 'lr3' / 'mutation-control.json'
CODE = r'''
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import create_app

with TemporaryDirectory() as tmp:
    with TestClient(create_app(str(Path(tmp)/'case.db'))) as client:
        def post(title):
            try:
                r=client.post('/issues',json={'title':title,'assignee_id':1})
                return {'code':r.status_code,'data':r.json() if r.status_code==201 else None}
            except Exception as error:
                return {'exception':type(error).__name__, 'message':str(error)[:120]}
        issue=post('Status case')
        i=issue['data']['id']
        client.patch(f'/issues/{i}/status',json={'status':'CLOSED'})
        re=client.patch(f'/issues/{i}/status',json={'status':'OPEN'})
        closed={'PATCH_http': re.status_code, 'GET_status': client.get(f'/issues/{i}').json()['status']}

        issue=post('Priority case')
        i=issue['data']['id']
        before=client.get(f'/issues/{i}').json()
        invalid=client.patch(f'/issues/{i}',json={'priority':'high','assignee_id':999})
        after=client.get(f'/issues/{i}').json()
        mixed={'PATCH_http':invalid.status_code,
          'GET_before':{'priority':before['priority'],'assignee_id':before['assignee_id']},
          'GET_after':{'priority':after['priority'],'assignee_id':after['assignee_id']}}

        normal=post('Save button')
        special=post("O'Brien")
        if 'data' in normal and normal['data']:
            normal['GET_title']=client.get('/issues/'+str(normal['data']['id'])).json()['title']
        if 'data' in special and special['data']:
            special['GET_title']=client.get('/issues/'+str(special['data']['id'])).json()['title']
        print(json.dumps({'M1_closed_to_open':closed,'M2_mixed_patch':mixed,
            'M3_title_normal':normal,'M3_title_apostrophe':special}))
'''

def main():
    observations = {}
    for name in ('R0', 'M1', 'M2', 'M3', 'M1-fixed', 'M3-fixed'):
        variant = ROOT if name == 'R0' else ROOT / 'experiments' / name
        environment = os.environ.copy()
        environment['PYTHONPATH'] = str(variant)
        environment['PYTHONDONTWRITEBYTECODE'] = '1'
        p = subprocess.run([sys.executable, '-c', CODE], cwd=variant, env=environment,
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if p.returncode:
            raise RuntimeError(f'{name}: {p.stderr[-2000:]}')
        observations[name] = json.loads(p.stdout)
        print(name, observations[name]['M1_closed_to_open'],
              observations[name]['M2_mixed_patch'],
              observations[name]['M3_title_apostrophe'].get('exception', 'OK'))
    DEST.write_text(json.dumps(observations, ensure_ascii=False, indent=2), encoding='utf-8')

if __name__ == '__main__':
    main()
