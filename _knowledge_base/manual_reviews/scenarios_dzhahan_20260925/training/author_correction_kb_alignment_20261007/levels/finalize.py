"""Check only new report links and hash its complete deliverable set."""
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote

OUT=Path(__file__).resolve().parent

def main():
    checks=[]
    for p in sorted(OUT.glob('*.md')):
        for match in re.finditer(r'\[[^\]]+\]\(([^)]+)\)',p.read_text(encoding='utf8')):
            link=match.group(1).strip('<>')
            if link.startswith(('https:','http:','mailto:')):continue
            raw,_,anchor=link.partition('#')
            target=(p.parent/unquote(raw)).resolve()
            exists=target.is_file()
            anchor_exists=not anchor or (exists and anchor in target.read_text(encoding='utf-8-sig'))
            checks.append({'source':p.name,'target':link,'exists':exists,'anchor_exists':anchor_exists})
    (OUT/'markdown_link_validation.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    assert all(c['exists'] and c['anchor_exists'] for c in checks),checks
    files=[{'path':p.relative_to(OUT).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='manifest.json' and '__pycache__' not in p.parts]
    (OUT/'manifest.json').write_text(json.dumps({'stage':'author_correction_kb_alignment_20261007/levels','runtime_modified':False,'files':files,'markdown_links_checked':len(checks)},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'files':len(files),'markdown_links':len(checks),'all_valid':True}))

if __name__=='__main__':main()
