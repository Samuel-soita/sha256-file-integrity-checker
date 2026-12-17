# FileWatch: File Integrity Monitor

**Week 1: Hashing Files in Python** (SkillMe Cybersecurity Internship)

A small Python script that calculates **SHA-256** (or SHA-1) hashes for every file in a folder. It shows how changing even one character produces a completely different hash. Hashing is the foundation of **file integrity checking**.

## ⚖️ Legal & Ethical Note

**Scanning, monitoring or attacking systems you do not own, or do not have written permission to test, is illegal** (for example under Kenya's Computer Misuse and Cybercrimes Act 2018 and similar laws elsewhere). It is also unethical.

This tool only monitors my own `test_folder`. Use it only on files and folders you own or have explicit written permission to monitor.

## What is a cryptographic hash?

A hash function turns any input (a file, a password, a message) into a fixed-length "fingerprint". SHA-256 always gives 64 hex characters. A good cryptographic hash is:

- **Deterministic:** the same input always gives the same hash.
- **Avalanche effect:** a tiny change in the input gives a completely different hash.
- **One-way:** you cannot rebuild the file from its hash.
- **Collision resistant:** it is practically impossible to find two different files with the same hash.

Because of this, if a file's hash changes, the file has changed. That is how integrity checkers, antivirus tools and software download pages detect tampering.

## Screenshots

**Every file hashed, and the hashes match Linux `sha256sum`:**

![Hash all files](screenshots/1-hash-all-files.png)

**Avalanche effect: adding one character changes 59 of 64 hex characters:**

![Avalanche demo](screenshots/2-avalanche-demo.png)

**Hashes before and after a one-character change (the edit is caught):**

![Detect change](screenshots/3-detect-change.png)

**Stretch goal (SHA-1) and clean error handling:**

![SHA-1 and errors](screenshots/4-sha1-and-errors.png)

**All 12 automated tests passing:**

![Tests passing](screenshots/5-tests-passing.png)

## Project structure

```
sha256-file-integrity-checker/
├── filewatch.py         # the script
├── test_filewatch.py    # 12 automated tests
├── test_folder/         # 6 small test files (my own)
├── screenshots/         # demo screenshots
└── README.md
```

## Usage

Requires Python 3.8+. It uses only the standard library, so there is nothing to install.

```bash
python3 filewatch.py                           # SHA-256 of every file in test_folder
python3 filewatch.py some_folder               # hash a different folder
python3 filewatch.py --algo sha1               # use SHA-1 instead of SHA-256
python3 filewatch.py --save baseline.json      # save hashes as a baseline
python3 filewatch.py --compare baseline.json   # detect changed / new / removed files
python3 filewatch.py --demo                    # show the avalanche effect
```

## How it works

- `hash_file(path)` opens the file in **binary mode (`'rb'`)**, so it works for any file type. It reads the file in **4096-byte chunks**, so even very large files use very little memory.
- Missing or unreadable files (not found, permission denied) print a warning and are skipped. The script does not crash.
- `--save` / `--compare` store the hashes in JSON, so you can check later whether anything changed.
- It works from any directory, because the default `test_folder` is found relative to the script.

### Exit codes (for use in scripts and automation)

| Code | Meaning |
|------|---------|
| `0` | Success / all files unchanged |
| `1` | `--compare` found modified, new or removed files |
| `2` | Error (folder not found, bad or missing baseline, cannot save, algorithm mismatch) |

## Demo: one character changes everything

```
$ python3 filewatch.py --save baseline.json
$ sed -i 's/fox/box/' test_folder/file3.txt        # change ONE character
$ python3 filewatch.py --compare baseline.json
[OK]        file1.txt
[OK]        file2.txt
[MODIFIED]  file3.txt
    before: b47cc0f104b62d4c7c30bcd68fd8e67613e287dc4ad8c310ef10cbadea9c4380
    after : aa3257cfdcdcce873025b599e3b54b1d8d5bd13cdb8b158798999a390a889c52
[OK]        file4.txt
...

WARNING: changes detected - file integrity check FAILED.
```

Running it twice on unchanged files gives identical hashes ("All files unchanged").

## Automated tests

```bash
python3 -m unittest -v
```

There are 12 tests. They check:

- official SHA-256 and SHA-1 test vectors (empty string, `"abc"`)
- identical hashes on repeated runs
- that a one-character change changes the hash
- correct chunked hashing of a file larger than one chunk
- missing files, unreadable files and missing folders, without crashing
- the `--save` / `--compare` workflow and its exit codes
- a corrupt baseline or an unwritable save path (clean error, no traceback)

## Verifying against system tools

The output matches the operating system's own tools:

- **Linux:** `sha256sum test_folder/*`
- **Windows:** `certutil -hashfile test_folder\file1.txt SHA256`

## Stretch goal: SHA-256 vs SHA-1

The script supports both through `--algo`. **SHA-256 is preferred** because:

- **SHA-1 is broken.** In 2017 Google and CWI published the *SHAttered* attack: two different PDF files with the same SHA-1 hash. Collisions now cost relatively little to produce, so an attacker could swap a file for a malicious one with the same SHA-1 hash.
- **SHA-256 has no known practical collisions.** Its 256-bit output (compared with 160 bits for SHA-1) gives a much larger security margin.
- Standards bodies (NIST), browsers and Git are moving away from SHA-1.

Use SHA-1 only for compatibility with old systems, never for security.
