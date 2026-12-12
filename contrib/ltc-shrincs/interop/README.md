# Cross-checking v4 signatures and backup recovery

This is a regtest companion to [the comparison](../comparison.md). It lives on the fork's validation branch so the node has no Go build dependency. The Go test keys derive from public bytes `00 01 … 1f`. Anyone can recreate them. Never use these scripts or keys for funds.

## What the two implementations agree on

The Go program reconstructs the [BIP341 default digest](https://bips.dev/341/#common-signature-message) for a single transaction template and computes the two Litecoin tags independently. It uses [CIRCL](https://pkg.go.dev/github.com/cloudflare/circl/sign/mldsa/mldsa44) for ML-DSA-44, [go-fn-dsa v0.2.0](https://github.com/pornin/go-fn-dsa/blob/v0.2.0/fndsa/util.go) in original Falcon mode for padded Falcon-512, and [btcec](https://pkg.go.dev/github.com/btcsuite/btcd/btcec/v2/schnorr) for BIP340. The special hash identifier selects the submission format. This test makes no claim of FN-DSA conformance.

The Python harness uses the existing functional test framework, liboqs 0.17.0 and the framework's Schnorr signer. Both sides sign in each of four modes. Go checks every signature, the Python framework recomputes every digest, and Litecoin Core validates every spend. One node accepts the transactions through its mempool. A second node sees them first in a block.

| Hybrid backup test | Matching Schnorr keys | Matching v4 programs | Outputs funded from liboqs and spent by Go |
|---|---:|---:|---:|
| ML-DSA-44 + Schnorr | 6/6 | 6/6 | 6/6 |
| Padded Falcon-512 + Schnorr | 6/6 | 0/6 | None attempted |

Each branch has indices 0, 1 and 2. Both implementations use the same path labels and HMAC in [restore.py](../restore.py). The ML-DSA implementations take the same 32-byte seed. For Falcon, the fixture offers both providers the same 48 bytes. The Go generator reads 32 and liboqs consumes all 48. Their public keys differ. A wallet would have to specify and preserve the exact key-generation procedure. The mismatch here is specific to these two derivation procedures. It says nothing about the validity of signatures under the correct public key.

## Reproduce

Run the [research build](../comparison.md#prepare-a-research-build) with `LTC_REGTEST_OQS_LIB` set. Start in the repository root with Go 1.25 or newer. CI pins Go 1.27.5. The first six commands check the public data without a running node.

```sh
cd contrib/ltc-shrincs/interop
export CGO_ENABLED=0
go mod download
go mod verify
go vet ./...
go test -count=1 -v ./...
scratch="$(mktemp -d)"
go build -trimpath -o "$scratch/interop" .
python3 regtest.py --configfile="$PWD/../../../test/config.ini" --interop="$scratch/interop" --replay
python3 regtest.py --configfile="$PWD/../../../test/config.ini" --interop="$scratch/interop" --output="$scratch/fresh"
"$scratch/interop" verify < "$scratch/fresh/vectors.json"
```

[The workflow](../../../.github/workflows/research.yml) runs both the recorded spends and a fresh set. Each uses its own chain. Go also checks changes to either signature, a missing co-signature and a different outpoint. Repeating the fresh test changes signatures and funding IDs.

## Public fixtures

[The 14 spends](testdata/vectors.json) reference one height-1 regtest coinbase. All outputs pay 3 LTC to version 4. In order, the first four use Go signatures and the next four use the liboqs harness. Each group uses tags `01`, `81`, `02`, `82`. The remaining six use Go to restore liboqs-derived ML-DSA hybrid receive and change outputs. Each payment has version 2, sequence and locktime zero, one input and one v1 output to the x-only generator key, with a fee of 20,000 litoshis. The txid is in display order. Programs and digests use hex. Each witness item uses base64 in stack order.

[The 12 recovery paths](testdata/recovery.json) record the two program commitments and the shared x-only public key. The public data contains no private key material. The test covers a single transaction shape and one public backup. It does not exercise other wallets, PSBTs, hardware signers, SQIsign, SHRINCS or MWEB.
