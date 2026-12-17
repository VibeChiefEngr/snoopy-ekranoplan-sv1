#!/usr/bin/env python3
"""OPSEC scan for this public repository.

Scans file contents, file paths, branch/tag names and commit messages for terms that must never be
published.  The term list is NOT stored in this repository: it is read (in this order) from
  --terms FILE, $OPSEC_TERMS_FILE, $OPSEC_TERMS_B64 (base64 of the file, used by CI), or
  ~/.config/snoopy-opsec/terms.txt
One Python regex per line (case-insensitive), '#' starts a comment.  No term list = exit 2 (fail closed).

Usage
  scripts/opsec_scan.py                    # working tree: tracked + untracked-not-ignored files
  scripts/opsec_scan.py --rev HEAD         # a commit tree + every commit message reachable from it
  scripts/opsec_scan.py --pre-push         # git pre-push hook mode (reads refs on stdin)
Optional .opsec-allowlist (in the repo): lines "path-glob<TAB>python-regex<TAB>reason"; a hit is
allowed only when its file matches the glob and the matched line matches the regex.
Binary files: only the path and PNG text metadata are scanned (image pixels need a separate OCR pass).
Exit 0 = clean, 1 = hits found, 2 = configuration error.
"""
import base64, fnmatch, os, re, subprocess, sys

def git(*a, inp=None):
    return subprocess.run(["git", *a], input=inp, capture_output=True, check=True).stdout

def load_terms(argv):
    src = None
    if "--terms" in argv:
        src = open(argv[argv.index("--terms") + 1], encoding="utf-8").read()
    elif os.environ.get("OPSEC_TERMS_FILE"):
        src = open(os.environ["OPSEC_TERMS_FILE"], encoding="utf-8").read()
    elif os.environ.get("OPSEC_TERMS_B64"):
        src = base64.b64decode(os.environ["OPSEC_TERMS_B64"]).decode("utf-8")
    else:
        p = os.path.expanduser("~/.config/snoopy-opsec/terms.txt")
        if os.path.isfile(p):
            src = open(p, encoding="utf-8").read()
    if not src:
        print("opsec_scan: no term list found (set OPSEC_TERMS_FILE / OPSEC_TERMS_B64) - failing closed", file=sys.stderr)
        sys.exit(2)
    pats = [l.split(" #")[0].strip() for l in src.splitlines() if l.strip() and not l.strip().startswith("#")]
    if not pats:
        print("opsec_scan: term list is empty - failing closed", file=sys.stderr); sys.exit(2)
    return re.compile("|".join("(?:%s)" % p for p in pats), re.I)

def load_allow(root):
    p = os.path.join(root, ".opsec-allowlist"); out = []
    if os.path.isfile(p):
        for l in open(p, encoding="utf-8"):
            if l.strip() and not l.startswith("#"):
                g, rx, why = (l.rstrip("\n").split("\t") + ["", ""])[:3]
                out.append((g, re.compile(rx), why))
    return out

def allowed(allow, path, line):
    return any(fnmatch.fnmatch(path, g) and rx.search(line) for g, rx, _ in allow)

def png_text(data):
    """tEXt / iTXt / zTXt metadata of a PNG (the only text a binary image carries; pixels need OCR, see README)."""
    import struct, zlib
    out, i = [], 8
    while i + 8 <= len(data):
        n, typ = struct.unpack(">I4s", data[i:i + 8]); body = data[i + 8:i + 8 + n]; i += 12 + n
        try:
            if typ == b"tEXt": out.append(body.replace(b"\0", b" ").decode("latin-1"))
            elif typ == b"zTXt": k, _, rest = body.partition(b"\0"); out.append(k.decode("latin-1") + " " + zlib.decompress(rest[1:]).decode("latin-1"))
            elif typ == b"iTXt": out.append(body.replace(b"\0", b" ").decode("utf-8", "replace"))
        except Exception:
            pass
        if typ == b"IEND": break
    return "\n".join(out)

def scan_blob(rx, allow, path, data, hits):
    if rx.search(path) and not allowed(allow, path, "<path>"):
        hits.append((path, 0, "<path>", rx.search(path).group(0)))
    if isinstance(data, bytes) and b"\0" in data[:8192]:          # binary: only its embedded text metadata is scannable
        data = png_text(data) if data[:8] == b"\x89PNG\r\n\x1a\n" else ""
    text = data.decode("utf-8", "replace") if isinstance(data, bytes) else data
    if not rx.search(text):
        return
    for i, line in enumerate(text.splitlines(), 1):
        m = rx.search(line)
        if m and not allowed(allow, path, line):
            hits.append((path, i, line.strip()[:160], m.group(0)))

def scan_rev(rx, allow, rev, hits, msg_range=None):
    files = [l.split("\t", 1) for l in git("ls-tree", "-r", rev).decode().splitlines()]
    for meta, path in files:
        typ, sha = meta.split()[1], meta.split()[2]
        if typ != "blob":
            continue
        scan_blob(rx, allow, path, git("cat-file", "blob", sha), hits)
    rng = msg_range or rev
    for c in git("log", "--format=%H%x00%an <%ae>%x00%B%x01", rng).decode().split("\x01"):
        if c.strip():
            h, who, body = (c.strip().split("\x00") + ["", ""])[:3]
            for i, line in enumerate((who + "\n" + body).splitlines(), 1):
                m = rx.search(line)
                if m:
                    hits.append(("commit:" + h[:9], i, line.strip()[:160], m.group(0)))

def main(argv):
    rx = load_terms(argv)
    root = git("rev-parse", "--show-toplevel").decode().strip()
    os.chdir(root); allow = load_allow(root); hits = []
    for ref in git("for-each-ref", "--format=%(refname:short)", "refs/heads", "refs/tags").decode().split():
        if rx.search(ref):
            hits.append(("ref:" + ref, 0, ref, rx.search(ref).group(0)))
    if "--pre-push" in argv:
        z = "0" * 40
        for l in sys.stdin.read().splitlines():
            lref, lsha, rref, rsha = l.split()
            if lsha == z:
                continue
            if rx.search(rref):
                hits.append(("remote-ref:" + rref, 0, rref, rx.search(rref).group(0)))
            scan_rev(rx, allow, lsha, hits, lsha if rsha == z else rsha + ".." + lsha)
    elif "--rev" in argv:
        scan_rev(rx, allow, argv[argv.index("--rev") + 1], hits)
    else:
        for path in git("ls-files", "-co", "--exclude-standard", "-z").decode().split("\0"):
            if path and os.path.isfile(path):
                scan_blob(rx, allow, path, open(path, "rb").read(), hits)
    for path, ln, txt, term in hits:
        print("%s:%d: [%s] %s" % (path, ln, term, txt))
    print("opsec_scan: %d hit(s)" % len(hits))
    return 1 if hits else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
