#!/usr/bin/env python3
"""
hash_files.py - Calculate cryptographic hashes for every file in a folder.

Only use this on folders you own or have written permission to monitor.

Usage examples:
    python3 hash_files.py                          # SHA-256 of every file in test_folder
    python3 hash_files.py my_folder                # a different folder
    python3 hash_files.py --algo sha1              # use SHA-1 instead
    python3 hash_files.py --save baseline.json     # save hashes for later comparison
    python3 hash_files.py --compare baseline.json  # show which files changed
    python3 hash_files.py --demo                   # show the avalanche effect
"""

import argparse
import hashlib
import json
import os
import sys

CHUNK_SIZE = 4096  # read 4 KB at a time so large files do not fill memory
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FOLDER = os.path.join(SCRIPT_DIR, "test_folder")
SUPPORTED_ALGORITHMS = ("sha256", "sha1")


def hash_file(path, algorithm="sha256"):
    """Return the hex digest of the file at `path`, or None if it cannot be read."""
    hasher = hashlib.new(algorithm)
    try:
        # 'rb' = read binary, so it works for any file type (text, images, exe...)
        with open(path, "rb") as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                hasher.update(chunk)
    except FileNotFoundError:
        print(f"[!] File not found: {path}", file=sys.stderr)
        return None
    except PermissionError:
        print(f"[!] Permission denied: {path}", file=sys.stderr)
        return None
    except OSError as e:
        print(f"[!] Could not read {path}: {e}", file=sys.stderr)
        return None
    return hasher.hexdigest()


def hash_folder(folder, algorithm="sha256"):
    """Hash every regular file in `folder`. Returns {filename: hash}."""
    if not os.path.isdir(folder):
        print(f"[!] Folder not found: {folder}", file=sys.stderr)
        return {}

    results = {}
    for name in sorted(os.listdir(folder)):
        path = os.path.join(folder, name)
        if os.path.isfile(path):
            digest = hash_file(path, algorithm)
            if digest is not None:
                results[name] = digest
    return results


def print_hashes(hashes, algorithm):
    if not hashes:
        print("No files hashed.")
        return
    width = max(len(name) for name in hashes)
    print(f"{'FILE'.ljust(width)}  {algorithm.upper()}")
    print("-" * (width + 2 + len(next(iter(hashes.values())))))
    for name, digest in hashes.items():
        print(f"{name.ljust(width)}  {digest}")
    print(f"\n{len(hashes)} file(s) hashed.")


def compare(old, new):
    """Print which files are unchanged, modified, added or removed.

    Returns True if anything changed.
    """
    changed = False
    for name in sorted(set(old) | set(new)):
        if name not in new:
            print(f"[REMOVED]   {name}")
            changed = True
        elif name not in old:
            print(f"[NEW]       {name}")
            changed = True
        elif old[name] != new[name]:
            print(f"[MODIFIED]  {name}")
            print(f"    before: {old[name]}")
            print(f"    after : {new[name]}")
            changed = True
        else:
            print(f"[OK]        {name}")
    if changed:
        print("\nWARNING: changes detected - file integrity check FAILED.")
    else:
        print("\nAll files unchanged - hashes are identical.")
    return changed


def demo(algorithm):
    """Show that a one-character change gives a completely different hash."""
    a, b = b"Hello World", b"Hello World!"
    ha = hashlib.new(algorithm, a).hexdigest()
    hb = hashlib.new(algorithm, b).hexdigest()
    diff = "".join("^" if x != y else " " for x, y in zip(ha, hb))
    print(f"{algorithm.upper()} avalanche effect demo\n")
    print(f"{a.decode()!r:16} -> {ha}")
    print(f"{b.decode()!r:16} -> {hb}")
    print(f"{'':16}    {diff}")
    print(f"\n{sum(c == '^' for c in diff)} of {len(ha)} hex characters differ "
          f"after adding a single '!'.")


def main():
    parser = argparse.ArgumentParser(description="Hash every file in a folder.")
    parser.add_argument("folder", nargs="?", default=DEFAULT_FOLDER,
                        help="folder to hash (default: test_folder next to this script)")
    parser.add_argument("--algo", choices=SUPPORTED_ALGORITHMS, default="sha256",
                        help="hash algorithm (default: sha256)")
    parser.add_argument("--save", metavar="FILE", help="save hashes to a JSON file")
    parser.add_argument("--compare", metavar="FILE",
                        help="compare current hashes with a saved JSON file")
    parser.add_argument("--demo", action="store_true",
                        help="show how a tiny change alters the hash")
    args = parser.parse_args()

    if args.demo:
        demo(args.algo)
        return

    if not os.path.isdir(args.folder):
        print(f"[!] Folder not found: {args.folder}", file=sys.stderr)
        sys.exit(2)

    hashes = hash_folder(args.folder, args.algo)

    if args.compare:
        try:
            with open(args.compare) as f:
                saved = json.load(f)
        except (OSError, json.JSONDecodeError) as e:
            print(f"[!] Could not load baseline {args.compare}: {e}", file=sys.stderr)
            sys.exit(2)
        if saved.get("algorithm") != args.algo:
            print(f"[!] Baseline uses {saved.get('algorithm')}, not {args.algo}.",
                  file=sys.stderr)
            sys.exit(2)
        # exit code 1 = files changed, so the script can be used in automation
        sys.exit(1 if compare(saved.get("hashes", {}), hashes) else 0)

    print_hashes(hashes, args.algo)

    if args.save:
        try:
            with open(args.save, "w") as f:
                json.dump({"algorithm": args.algo, "hashes": hashes}, f, indent=2)
        except OSError as e:
            print(f"[!] Could not save baseline to {args.save}: {e}", file=sys.stderr)
            sys.exit(2)
        print(f"Saved hashes to {args.save}")


if __name__ == "__main__":
    main()
