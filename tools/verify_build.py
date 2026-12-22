# Usage: python3 tools/verify_build.py <web dir> <board> [<board> ...]
# Checks a built board before it is published to the web flasher (builds chat, 2026-12-01). For each board:
#   - manifest/<id>.json names that board and has a version
#   - firmware/<id>.bin matches the manifest's size and sha256
#   - firmware/<id>.ota.bin matches the manifest's ota size and sha256
#   - the ota "sig" (over SHA-256 of the image) and "vsig" (over SHA-256(image sha256 || "TDDv" || version)) are valid
#     ECDSA P-256 signatures by one of the owner's two signing keys (KEYS below; before D1.21 only the old PC key)
#   - the signed app image is the one inside the install image, and the firmware carries the public key(s)
#   - D0.68 and newer: the app image carries exactly one board mark, "TDBRD1:<this board's id>|" (the Guard refuses an
#     update without its own; firmware core/ota.h)
# Prints "OK <id> <version>" or "FAIL <id>: <reason>" per board; exits 1 if any board fails.
# Works for both the PC builder's output and the app build's (Android Studio runs the same build_all.ps1).
import hashlib, json, re, sys
import os, shutil, subprocess, tempfile

# D1.21 (owner Dec 21 2026): a new signing key, the same on the Mac and the PC, replaces the old one that exists only on the
# PC. Guards on D1.21 and newer trust both; older ones only the old key. Releases use the new key from D1.23 on (owner Dec 22 2026).
KEYS = [("old PC key", "04f4ea0c330f7f658c2847612f057141d810c256a5d215e11d233109f7dfb246d90571db8a2b483a56195a2e27f48a84294cfb285f580c14b799287b9b20b02afd"),
        ("new key", "04483eb0741fc492ab451d8ae7de5e696f42a8a2066ddcf805c1b9fd54196607514a072bfe17e7b76df0fae770c84964aa764b15157d384c892bedcd26418bdb4b")]


def _openssl() -> str:
    for p in ("/opt/homebrew/opt/openssl@3/bin/openssl", r"C:\Program Files\Git\usr\bin\openssl.exe", shutil.which("openssl")):
        if p and os.path.isfile(p):
            return p
    raise RuntimeError("openssl not found")


def _der_int(b: bytes) -> bytes:
    b = b.lstrip(b"\0") or b"\0"
    if b[0] & 0x80:
        b = b"\0" + b
    return bytes([2, len(b)]) + b


def sig_ok(pub_hex: str, digest: bytes, sig_hex: str) -> bool:
    if not re.fullmatch(r"[0-9a-fA-F]{128}", sig_hex or ""):
        return False
    raw = bytes.fromhex(sig_hex)
    body = _der_int(raw[:32]) + _der_int(raw[32:])
    with tempfile.TemporaryDirectory() as d:
        def put(n, b):
            with open(os.path.join(d, n), "wb") as f:
                f.write(b)
            return os.path.join(d, n)
        r = subprocess.run([_openssl(), "pkeyutl", "-verify", "-pubin", "-keyform", "DER",
                            "-inkey", put("p", bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d030107034200" + pub_hex)),
                            "-in", put("h", digest), "-sigfile", put("s", bytes([0x30, len(body)]) + body)], capture_output=True, text=True)
    return r.returncode == 0 and "Verified Successfully" in r.stdout


def check(web: str, bid: str) -> str:
    m = json.load(open(f"{web}/manifest/{bid}.json", encoding="utf-8-sig"))
    ver = m.get("version")
    if m.get("board") != bid or not ver:
        return f"FAIL {bid}: manifest is for {m.get('board')!r}, version {ver!r}"
    img = open(f"{web}/firmware/{bid}.bin", "rb").read()
    if len(img) != m.get("size") or hashlib.sha256(img).hexdigest() != m.get("sha256"):
        return f"FAIL {bid}: install image does not match its manifest"
    o = m.get("ota") or {}
    app = open(f"{web}/firmware/{bid}.ota.bin", "rb").read()
    h = hashlib.sha256(app).digest()
    if len(app) != o.get("size") or h.hex() != o.get("sha256"):
        return f"FAIL {bid}: signed app image does not match its manifest"
    vm = re.fullmatch(r"D(\d+)\.(\d+)", ver)
    vn = (int(vm.group(1)), int(vm.group(2))) if vm else (0, 0)
    both = vn >= (1, 21)
    signer = next((k for k in (KEYS if both else KEYS[:1]) if sig_ok(k[1], h, o.get("sig"))), None)
    if not signer:
        return f"FAIL {bid}: sig is not by the owner's signing key"
    if not sig_ok(signer[1], hashlib.sha256(h + b"TDDv" + ver.encode()).digest(), o.get("vsig")):
        return f"FAIL {bid}: version signature (vsig) is not valid for {ver}"
    if app not in img:
        return f"FAIL {bid}: the signed app image is not the one inside the install image"
    for name, k in KEYS if both else KEYS[:1]:
        if k.encode() not in app:
            return f"FAIL {bid}: the firmware does not carry the public key of the {name}"
    if vn >= (0, 68):
        marks = sorted(set(re.findall(rb"TDBRD1:([a-z0-9_]+)\|", app)))
        if marks != [bid.encode()]:
            return f"FAIL {bid}: board mark in the app image is {[x.decode() for x in marks]}, expected ['{bid}']"
    return f"OK {bid} {ver} ({signer[0]})"


if __name__ == "__main__":
    web, ids = sys.argv[1], sys.argv[2:]
    bad = False
    for b in ids:
        try:
            r = check(web, b)
        except Exception as e:   # missing file, bad JSON, bad hex
            r = f"FAIL {b}: {e}"
        print(r)
        bad |= r.startswith("FAIL")
    sys.exit(1 if bad else 0)
