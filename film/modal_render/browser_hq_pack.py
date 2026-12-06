"""Pack only the built twin's public browser assets, never raw exports or env files."""
import argparse
import hashlib
import json
import tarfile
from pathlib import Path


def pack(root, target):
    root=root.resolve()
    if target.exists():
        raise FileExistsError(target)
    manifest=json.loads((root/'data/seattle/seattle-browser.json').read_text())
    names={'future.html','data/cities.json','data/seattle/seattle-browser.json',
           'data/seattle/seattle-ring-city.json','data/seattle/seattle-ring-city.glb',
           'data/seattle/seattle-hazards.json','data/seattle/seattle-hazards.bin'}
    names.update(str(p.relative_to(root)) for p in (root/'assets').rglob('*') if p.is_file())
    names.update('data/seattle/'+name for name in manifest['files'])
    today=root/'data/seattle/seattle-today-stream.json'
    if today.exists():
        before=json.loads(today.read_text())
        if before['modelId']!=manifest['modelId'] or before['planId']!=manifest['planId']:
            raise ValueError('Today cache differs from the proposed model; ask the producer for matching assets')
        names.add('data/seattle/seattle-today-stream.json')
        names.update('data/seattle/'+name for name in before['files'])
    names.update(str(p.relative_to(root)) for p in (root/'data/seattle/sim').rglob('*') if p.is_file())
    for name in names:
        source=(root/name).resolve()
        if not source.is_relative_to(root) or not source.is_file() or source.name.startswith('.env'):
            raise ValueError(f'Not a permitted built public asset: {name}')
    target.parent.mkdir(parents=True,exist_ok=True)
    with tarfile.open(target,'x:gz',compresslevel=1) as archive:
        for name in sorted(names):
            archive.add(root/name,arcname=name,recursive=False)
    with target.open('rb') as source:
        digest=hashlib.file_digest(source,'sha256').hexdigest()
    receipt={'archive':str(target),'sha256':digest,'bytes':target.stat().st_size,
             'files':sorted(names),'modelId':manifest['modelId'],'planId':manifest['planId']}
    target.with_suffix(target.suffix+'.json').write_text(json.dumps(receipt,indent=2))
    return receipt


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--dist',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(pack(args.dist,args.output),indent=2))
