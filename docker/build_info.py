"""Capture installed package metadata, not CLI-version-dependent exports."""
import json
from pathlib import Path
import subprocess
import sys


def export(prefix, output):
    packages = []
    for path in sorted((prefix / 'conda-meta').glob('*.json')):
        raw = json.loads(path.read_text())
        packages.append({k: raw.get(k) for k in ('name','version','build','subdir','channel','url','sha256','md5')})
    if not packages:
        raise RuntimeError(f'No installed package metadata: {prefix}')
    (output / (prefix.name + '-packages.json')).write_text(json.dumps(packages, indent=2)+'\n')
    # Explicit specs only if every installed package has a recorded URL.
    if all(p['url'] for p in packages):
        lines = ['@EXPLICIT'] + [p['url'] + ('#'+p['md5'] if p['md5'] else '') for p in packages]
        (output / (prefix.name + '-explicit.txt')).write_text('\n'.join(lines)+'\n')


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    for prefix in (Path('/opt/conda'), Path('/opt/conda/envs/amr')):
        export(prefix, output)
    for filename, cmd in {'amrfinder-db.txt':['amrfinder','--database_version'],
                          'abricate-db.txt':['abricate','--list'],
                          'mlst-schemes.txt':['mlst','--list']}.items():
        res = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (output / filename).write_text(res.stdout)

if __name__ == '__main__':
    main(Path(sys.argv[1]))
