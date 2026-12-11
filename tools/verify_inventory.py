#!/usr/bin/env python3
"""Verify the original Beta 0.37 payload in a checked-out ZK_Clothes repo."""
import argparse
import hashlib
from pathlib import Path, PurePosixPath
import re
import sys


def verify(root):
    root = Path(root).resolve()
    manifest = root / 'docs' / 'SHA256SUMS.txt'
    rows = manifest.read_text(encoding='utf-8').splitlines()
    if len(rows) != 230:
        raise ValueError(f'Expected 230 original manifest entries; got {len(rows)}')
    seen = set()
    missing, changed = [], []
    for line in rows:
        m = re.fullmatch(r'([0-9a-f]{64})  (.+)', line)
        if not m:
            raise ValueError('Malformed manifest line')
        expected, relative = m.groups()
        rel = PurePosixPath(relative)
        if rel.is_absolute() or '..' in rel.parts or '\\' in relative or relative in seen:
            raise ValueError(f'Unsafe or duplicate path: {relative}')
        seen.add(relative)
        path = root.joinpath(*rel.parts)
        if not path.is_file():
            missing.append(relative)
            continue
        if not path.resolve().is_relative_to(root):
            raise ValueError(f'Path outside repository: {relative}')
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(chunk)
        if digest.hexdigest() != expected:
            changed.append(relative)
    return len(rows), missing, changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', default='.')
    args = parser.parse_args()
    try:
        total, missing, changed = verify(args.root)
    except (OSError, ValueError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 2
    for name in missing:
        print(f'MISSING: {name}')
    for name in changed:
        print(f'HASH MISMATCH: {name}')
    print(f'Original files verified: {total-len(missing)-len(changed)}/{total}; manifest present')
    print('Native Blender/Roblox validation is separate.')
    return 1 if missing or changed else 0


if __name__ == '__main__':
    raise SystemExit(main())
