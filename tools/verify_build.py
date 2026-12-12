# Usage: python3 tools/verify_build.py <web dir> <board> [<board> ...]
# Checks a built board before it is published to the web flasher (builds chat, 2026-12-01). For each board:
#   - manifest/<id>.json names that board and has a version
#   - firmware/<id>.bin matches the manifest's size and sha256
#   - firmware/<id>.ota.bin matches the manifest's ota size and sha256
#   - the ota "sig" (over SHA-256 of the image) and "vsig" (over SHA-256(image sha256 || "TDDv" || version)) are valid
#     ECDSA P-256 signatures by the owner's signing key (TrailDashOtaSigning on the build PC), pinned below
#   - the signed app image is the one inside the install image, and the install image carries the same public key
#   - D0.68 and newer: the app image carries exactly one board mark, "TDBRD1:<this board's id>|" (the Guard refuses an
#     update without its own; firmware core/ota.h)
# Prints "OK <id> <version>" or "FAIL <id>: <reason>" per board; exits 1 if any board fails.
# Works for both the PC builder's output and the app build's (Android Studio runs the same build_all.ps1).
import hashlib, json, re, sys
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import Prehashed, encode_dss_signature
from cryptography.hazmat.primitives import hashes
from cryptography.exceptions import InvalidSignature

PUB_HEX = ("04f98df8f9077cfad9bed1afd236721e2fb3633489047d9173fd05496017c1eba3"
           "43e2efda3bc187c109bd66b22eb18e8a81db40eb6700b347130462c35ea4a5fa")
PUB = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), bytes.fromhex(PUB_HEX))


def sig_ok(digest: bytes, sig_hex: str) -> bool:
    raw = bytes.fromhex(sig_hex)
    if len(raw) != 64:
        return False
    der = encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big"))
    try:
        PUB.verify(der, digest, ec.ECDSA(Prehashed(hashes.SHA256())))
        return True
    except InvalidSignature:
        return False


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
    if not sig_ok(h, o.get("sig", "")):
        return f"FAIL {bid}: sig is not by the owner's signing key"
    if not sig_ok(hashlib.sha256(h + b"TDDv" + ver.encode()).digest(), o.get("vsig", "")):
        return f"FAIL {bid}: version signature (vsig) is not valid for {ver}"
    if app not in img:
        return f"FAIL {bid}: the signed app image is not the one inside the install image"
    if PUB_HEX.encode() not in img:
        return f"FAIL {bid}: install image does not carry the owner's public key"
    vm = re.fullmatch(r"D(\d+)\.(\d+)", ver)
    if vm and (int(vm.group(1)), int(vm.group(2))) >= (0, 68):
        marks = sorted(set(re.findall(rb"TDBRD1:([a-z0-9_]+)\|", app)))
        if marks != [bid.encode()]:
            return f"FAIL {bid}: board mark in the app image is {[x.decode() for x in marks]}, expected ['{bid}']"
    return f"OK {bid} {ver}"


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
