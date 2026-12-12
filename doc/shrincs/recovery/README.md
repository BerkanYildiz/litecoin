# Can another signer spend the original output?

A wallet that needs to move funds after quantum advances or AI-assisted cryptanalysis still needs the original keys. The tests below separate signature verification from restoring the ability to spend a hybrid output. See the [Litecoin threat model](../README.md#what-could-shorten-the-migration-window).

The public [Litecoin regtest harness](https://github.com/BerkanYildiz/litecoin/tree/a95ac14c7b15d6fe12437ffc92654840d4ba939d/contrib/ltc-shrincs/pqdesc) uses only synthetic outputs. The fixed Falcon backup contains bytes 00 through 1f. It is public. Never send real LTC to these scripts.

## Falcon verification and recovery

The original six paths below are included in the [later 8,192-key comparison](../falcon-v1/README.md). That study also tests a separate Go implementation of the deterministic recovery profile.

[Six confirmed witnesses](falcon.json) cover receive and change indices 0, 1 and 2. Bouncy Castle 2.7.0 reproduced the original liboqs 0.17.0 public keys and signed the Falcon messages. The Python harness signed the Schnorr component. Two regtest nodes confirmed all six payments at 512 vB each.

[The Go test](falcon_recovery_test.go) checks the original program, computes the spend digest and verifies both signatures. It then replaces just the Falcon public key with the one derived locally by go-fn-dsa v0.2.0. All six original keys verified the same messages and signatures that all six local keys rejected. Every Schnorr key matched. See [the run log](results.txt).

The [Go generator](https://github.com/pornin/go-fn-dsa/blob/v0.2.0/fndsa/kgen.go) consumed 32 bytes. [liboqs](https://github.com/open-quantum-safe/liboqs/blob/0.17.0/src/sig/falcon/pqclean_falcon-padded-512_clean/pqclean.c) and the [Bouncy Castle fixture](https://github.com/BerkanYildiz/litecoin/blob/a95ac14c7b15d6fe12437ffc92654840d4ba939d/contrib/ltc-shrincs/pqdesc/falcon/Program.cs) used 48 bytes. Length is one observable difference. Reproducing the entire seed expansion, key generation and encoding is the compatibility requirement.

### Repeat the test

From a checkout containing this directory, fetch the immutable [Go harness](https://github.com/BerkanYildiz/litecoin/tree/a3ff0fbbbf856105a39ccc9f4f934e7834517da9/contrib/ltc-shrincs/interop). Go 1.27.5 was used for the recorded run.

```sh
study="$PWD/doc/shrincs/recovery"
scratch="$(mktemp -d)"
git fetch https://github.com/BerkanYildiz/litecoin.git a3ff0fbbbf856105a39ccc9f4f934e7834517da9
git archive a3ff0fbbbf856105a39ccc9f4f934e7834517da9 contrib/ltc-shrincs/interop | tar -xf - -C "$scratch"
cd "$scratch/contrib/ltc-shrincs/interop"
cp "$study/falcon_recovery_test.go" .
cp "$study/falcon.json" testdata/
export CGO_ENABLED=0
go mod download
go mod verify
go vet ./...
go test -count=1 -v ./...
```

For fresh witnesses follow the [test instructions](../../../contrib/ltc-shrincs/pqdesc/README.md) with `--vectors` pointing to a new file, then use that file as `testdata/falcon.json`. Fresh signatures vary.

## Wallet and backup checks

The [results](results.txt) include selected native cases, v3 and v4 regressions, ML-DSA-44 PSBT v0/v2 payments with and without Schnorr, cold change recovery and an unbroadcast compact SHRINCS signature followed by a stateless fee change. All current node runs here used a walletless Windows x64 research build. The [Linux runs](../linux/README.md) predate the PSBT additions.

The separate [PQDESC check](pqdesc/README.md) exercises the draft's public vectors and two change examples offline. It uses a placeholder message. The Litecoin tests exercise the local v4 spending rules. Neither demonstrates Bitcoin activation or production wallet compatibility.
