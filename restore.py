"""Restore the archived Phase 1 inputs without altering existing files.

Requires Python 3.14+ (standard-library Zstandard support).
"""
import argparse
import hashlib
import os
import json
from pathlib import Path, PurePosixPath
import tarfile
import tempfile
from compression import zstd

ROOT = Path(__file__).resolve().parent
MANIFEST = json.loads((ROOT / 'manifest.json').read_text(encoding='utf-8'))

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def process(dataset, destination, verify_only):
    print(f"Checking {dataset['name']}...", flush=True)
    members = dataset['files']
    seen = set()
    with tempfile.TemporaryDirectory(prefix='fyp_raw_') as tmp:
        joined = Path(tmp) / 'archive.tar.zst'
        digest = hashlib.sha256()
        with joined.open('wb') as output:
            for part in dataset['parts']:
                path = ROOT / part['path']
                if path.stat().st_size != part['bytes'] or sha(path) != part['sha256']:
                    raise ValueError(f'Missing or damaged archive part: {path}')
                with path.open('rb') as stream:
                    while chunk := stream.read(8 * 1024 * 1024):
                        output.write(chunk)
                        digest.update(chunk)
        if digest.hexdigest() != dataset['sha256']:
            raise ValueError('Combined archive hash mismatch')
        with zstd.ZstdFile(joined, 'r') as stream, tarfile.open(fileobj=stream, mode='r|') as archive:
            for member in archive:
                path = PurePosixPath(member.name)
                if (not member.isfile() or path.is_absolute() or '..' in path.parts
                    or member.name not in members or member.name in seen
                    or path.parts[:2] != ('phase1_datasets', dataset['name'])):
                    raise ValueError(f'Unexpected archive member: {member.name}')
                expected = members[member.name]
                if member.size != expected['bytes']:
                    raise ValueError(f'Size mismatch: {member.name}')
                seen.add(member.name)
                data = archive.extractfile(member)
                target = destination.joinpath(*path.parts)
                # Refuse symlinks or path escapes and never overwrite differing files.
                if not target.resolve().is_relative_to(destination) or target.is_symlink():
                    raise ValueError(f'Unsafe extraction path: {target}')
                if verify_only or target.exists():
                    if hashlib.file_digest(data, 'sha256').hexdigest() != expected['sha256']:
                        raise ValueError(f'Damaged source: {member.name}')
                    if not verify_only and (not target.is_file() or sha(target) != expected['sha256']):
                        raise FileExistsError(f'Existing file differs: {target}')
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                temporary = target.with_name(target.name + '.fyp-restoring')
                if temporary.exists():
                    raise FileExistsError(temporary)
                try:
                    content_hash = hashlib.sha256()
                    with temporary.open('xb') as output:
                        while chunk := data.read(8 * 1024 * 1024):
                            output.write(chunk)
                            content_hash.update(chunk)
                    if content_hash.hexdigest() != expected['sha256']:
                        raise ValueError(f'Damaged source: {member.name}')
                    # Windows rename and POSIX hard-link creation refuse existing targets.
                    if os.name == 'nt':
                        temporary.rename(target)
                    else:
                        target.hardlink_to(temporary)
                finally:
                    temporary.unlink(missing_ok=True)
        if seen != set(members):
            raise ValueError('Archive contains an incomplete set of files')
    print(f"{dataset['name']}: {len(seen)} files verified.", flush=True)

def process_dataset(dataset, destination, verify_only):
    streams = dataset.get('streams')
    if not streams:
        process(dataset, destination, verify_only)
        return
    files = {}
    parts = []
    for stream in streams:
        if set(files).intersection(stream['files']):
            raise ValueError('Duplicate files across archive streams')
        files.update(stream['files'])
        parts.extend(stream['parts'])
    if files != dataset['files'] or parts != dataset['parts']:
        raise ValueError('Archive streams do not match dataset manifest')
    for stream in streams:
        print(f"Stream: {stream['label']}", flush=True)
        process({**stream, 'name': dataset['name']}, destination, verify_only)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--destination', type=Path, default=Path.cwd())
    parser.add_argument('--dataset', action='append', choices=[d['name'] for d in MANIFEST['datasets']])
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    for dataset in MANIFEST['datasets']:
        if not args.dataset or dataset['name'] in args.dataset:
            process_dataset(dataset, args.destination.resolve(), args.verify_only)

if __name__ == '__main__':
    main()

