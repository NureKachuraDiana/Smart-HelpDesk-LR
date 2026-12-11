"""Regenerate independent LR3 mutant copies from the current R0 app/tests.

Keeps mutant code outside Git by LR3/.gitignore. No production code is changed.
Usage: python LR3/scripts/prepare_mutants.py
"""
from pathlib import Path
import difflib
import shutil

LR3 = Path(__file__).resolve().parents[1]
SRC = (LR3 / 'app' / 'main.py').read_text(encoding='utf-8-sig')


def replace_once(text, old, new, label):
    if text.count(old) != 1:
        raise RuntimeError(f'{label}: expected exactly one source block; got {text.count(old)}')
    return text.replace(old, new, 1)


m1 = replace_once(SRC, '"CLOSED": {"CLOSED"},',
                  '"CLOSED": {"CLOSED", "OPEN"},', 'M1')

m2 = replace_once(
    SRC,
    '        values = validate_issue_patch(await get_json(request))',
    '''        payload = await get_json(request)
        # LR3 M2 ONLY: intentionally commits valid data before input validation.
        if (
            isinstance(payload, dict)
            and payload.get("priority") == "high"
            and payload.get("assignee_id") == 999
        ):
            with connect(app.state.db_path) as early_commit:
                early_commit.execute(
                    "UPDATE issues SET priority = ? WHERE id = ?",
                    ("high", issue_id),
                )
        values = validate_issue_patch(payload)''',
    'M2',
)

sql_before='''            cursor = connection.execute(
                """
                INSERT INTO issues
                    (title, description, status, priority, assignee_id, created_at)
                VALUES (?, ?, 'OPEN', ?, ?, ?)
                """,
                (
                    values["title"],
                    values["description"],
                    values["priority"],
                    values["assignee_id"],
                    timestamp(),
                ),
            )'''
sql_after='''            # LR3 M3 ONLY: deliberately vulnerable SQL construction, never merge.
            cursor = connection.execute(
                f"""
                INSERT INTO issues
                    (title, description, status, priority, assignee_id, created_at)
                VALUES ('{values["title"]}', ?, 'OPEN', ?, ?, ?)
                """,
                (
                    values["description"],
                    values["priority"],
                    values["assignee_id"],
                    timestamp(),
                ),
            )'''
m3=replace_once(SRC,sql_before,sql_after,'M3')

variants={'M1':m1,'M2':m2,'M3':m3,'M1-fixed':SRC,'M3-fixed':SRC}
patches=LR3/'experiments'/'patches'
patches.mkdir(parents=True, exist_ok=True)

for name,content in variants.items():
    dst=LR3/'experiments'/name
    (dst/'app').mkdir(parents=True,exist_ok=True)
    (dst/'tests').mkdir(parents=True,exist_ok=True)
    for p in (LR3/'app').glob('*.py'):
        shutil.copy2(p,dst/'app'/p.name)
    for p in (LR3/'tests').glob('*.py'):
        shutil.copy2(p,dst/'tests'/p.name)
    (dst/'app'/'main.py').write_text(content,encoding='utf-8')
    if name in ('M1','M2','M3'):
        before,after=SRC,content
        base='R0/app/main.py'
    else:
        before,after=variants[name.split('-')[0]],SRC
        base=name.split('-')[0]+'/app/main.py'
    diff=''.join(difflib.unified_diff(
        before.splitlines(True),after.splitlines(True),
        fromfile=base,tofile=name+'/app/main.py'
    ))
    (patches/(name+'.diff')).write_text(diff,encoding='utf-8')
    print(name,'prepared',len(content),'chars')

print('Copies are Git-ignored; commit only clean LR3 files and evidence.')
