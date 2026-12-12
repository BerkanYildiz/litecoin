"""Reproduce the four pinned PQDESC cases and generate two change-branch examples."""

from base64 import b64encode, b64decode
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from descriptors import descsum_create


def sha(data):
    return sha256(data).digest()


def field(data):
    size = len(data)
    prefix = bytes([size]) if size < 253 else b"\xfd" + size.to_bytes(2, "little")
    return prefix + data


def read(stream):
    size = stream.read(1)[0]
    if size == 253:
        size = int.from_bytes(stream.read(2), "little")
    data = stream.read(size)
    assert len(data) == size
    return data


def packet(key, tag, digest, signature=None):
    tx = bytes.fromhex("0100000001") + b"\x11" * 32 + bytes(5) + b"\xff" * 4 + b"\x01" + bytes(13)
    global_map = field(b"\x00") + field(tx) + bytes(1)
    input_map = field(bytes([0x21, tag])) + field(key) + field(b"\x23") + field(digest)
    if signature:
        input_map += field(bytes([0x22, tag])) + field(signature)
    return b"psbt\xff" + global_map + input_map + bytes(2)


def unpack(data, tag):
    stream = BytesIO(data)
    assert stream.read(5) == b"psbt\xff"
    assert read(stream) == b"\x00" and len(read(stream)) == 60 and read(stream) == b""
    fields = {}
    while name := read(stream):
        assert name not in fields
        fields[name] = read(stream)
    assert stream.read() == b"\x00" and len(fields) == 3
    key = fields[bytes([0x21, tag])]
    assert sha(sha(key)) == fields[b"\x23"]
    return key, fields[bytes([0x22, tag])]


def main(binary):
    if not __debug__:
        raise RuntimeError("Run without -O")
    raw = Path("public.json").read_bytes()
    assert sha(raw).hex() == "fbd98376ed4f1b610adbbc7a0500be21883bffd61e955c185a6abaa3b51f02a1"
    fixture = json.loads(raw)
    pinned = {(v["algo_id"], v["path"]): v for v in fixture["cases"]}
    assert len(pinned) == 4
    fingerprint = sha(bytes([1]) * 32)[:4].hex()
    assert fingerprint == fixture["origin_fingerprint_hex"]
    changes = []
    signed = []
    records = json.loads(subprocess.check_output([binary]))
    for case in records:
        tag, path = case["Algorithm"], case["Path"]
        key = b64decode(case["Key"], validate=True)
        signature = b64decode(case["Signature"], validate=True)
        name = {1: "mldsa", 2: "slhdsa"}[tag]
        digest = sha(sha(key))
        descriptor = descsum_create(f"pqlr({name}([{fingerprint}/{path}]{key.hex()}))")
        creator = packet(key, tag, digest)
        row = dict(algorithm={1: "ML-DSA-44", 2: "SLH-DSA-SHA2-128s"}[tag], algo_id=tag, path=path,
                   public_key_hex=key.hex(), public_key_len=len(key), leaf_commit_hash256_hex=digest.hex(),
                   descriptor=descriptor, psbt_creator_hex=creator.hex())
        if path == "360h/1h/0h":
            changes.append(row)
        else:
            assert pinned.pop((tag, path)) == row
        decoded_key, decoded_sig = unpack(packet(key, tag, digest, signature), tag)
        signed.append(dict(Algorithm=tag, Path=path, Key=b64encode(decoded_key).decode(),
                           Signature=b64encode(decoded_sig).decode()))
        print(row["algorithm"], path, "creator bytes", len(creator), "checksum", descriptor[-9:], flush=True)
    assert not pinned and len(signed) == 6 and {x["algo_id"] for x in changes} == {1, 2}
    assert len({x["Key"] for x in signed}) == 6
    subprocess.run([binary, "verify"], input=json.dumps(signed), text=True, check=True)
    Path("change.json").write_bytes((json.dumps(changes, indent=2) + "\n").encode())
    print("Matched four published cases. Generated two new change examples. Used the reference stand-in only.")


if __name__ == "__main__":
    main(sys.argv[1])
