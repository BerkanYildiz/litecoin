# Reproduce the PQDESC wallet examples

A wallet preparing for quantum attacks or AI-assisted cryptanalysis needs an unambiguous record of its signing rules. These offline examples test how two tools exchange descriptors and signing data. They do not establish that a payment can be recovered on Litecoin. See the [Litecoin threat model](../../README.md#what-could-shorten-the-migration-window).

Run from this directory with Go 1.25 or later and Python 3.10 or later. The recorded run used Go 1.27.5, CIRCL v1.6.5 and Python 3.12.16 on Windows x64. Keep Python assertions enabled.

```sh
curl -fL https://raw.githubusercontent.com/quantova-inc/pq-sign-vectors/47918733a71cb0a56225e7d1bfb235fd9c45314e/bitcoin-pqdesc/vectors.json -o public.json
go mod download
go mod verify
go vet ./...
go build -trimpath -mod=readonly -o checker.exe main.go
python check.py ./checker.exe
```

The only backup is the public vector of 32 bytes set to 01. The checker uses Go HKDF-SHA256 and CIRCL key generation. Python reconstructs the descriptors, double-SHA256 commitments and creator PSBTs. It checks every field against the four cases in [public.json](https://github.com/quantova-inc/pq-sign-vectors/blob/47918733a71cb0a56225e7d1bfb235fd9c45314e/bitcoin-pqdesc/vectors.json) after checking the file hash.

The two `360h/1h/0h` rows in `change.json` are proposed additions at [bitcoin/bips#2409](https://github.com/bitcoin/bips/pull/2409/commits/77f685607b256fc78f72171b8c6b4782374deeed). The script regenerates that file. Expected output is in `results.txt`.

All six signature round trips use the [reference stand-in message](https://github.com/quantova-inc/pq-sign-vectors/blob/47918733a71cb0a56225e7d1bfb235fd9c45314e/bitcoin-pqdesc/pqdesc_ref.py). CIRCL verifies the signatures after a Python PSBT serialization and parse, then rejects a changed signature in each case. This test does not exercise Bitcoin consensus, the reference ctypes bindings or a real transaction sighash.

The descriptor checksum helper is from the Litecoin Core functional test framework. See COPYING for the MIT license.
