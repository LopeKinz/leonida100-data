"""Record content hashes so the iPhone can reuse unchanged files across data updates."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'data'


def update(directory: Path, check: bool = False):
    index = directory / 'manifest.json'
    manifest = json.loads(index.read_text('utf-8'))
    digests = {}
    for name in manifest['files']:
        file = (directory / name).resolve()
        if not file.is_relative_to(directory.resolve()) or file == index.resolve() or file.suffix != '.json':
            raise ValueError(f'Invalid path: {name}')
        digests[name] = hashlib.sha256(file.read_bytes()).hexdigest()
    if manifest.get('sha256') == digests:
        print(f'{len(digests)} files verified')
        return
    if check:
        raise SystemExit('Stale file hashes. Run python tools/stamp_data.py')
    manifest['sha256'] = digests
    manifest['updated'] = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    index.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + '\n', 'utf-8')
    print(f'{len(digests)} hashes written')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    update(ROOT, **vars(parser.parse_args()))
