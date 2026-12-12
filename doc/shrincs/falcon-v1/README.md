# Deterministic Falcon-512 recovery results

A quantum attack on Schnorr or AI-assisted cryptanalysis of Falcon could force a wallet to migrate. A hybrid output still requires both signatures. This study asks whether a replacement wallet can reproduce both keys and authorize the transfer. See the [Litecoin threat model](../README.md#what-could-shorten-the-migration-window).

[Profile and reproduction commands](https://github.com/BerkanYildiz/litecoin/blob/ab4ae51c5aa5a8f71369bfa8c2e1c7779abe9203/contrib/ltc-shrincs/pqdesc/profile/README.md) · [Counts](summary.csv) · [All 8,192 public paths](programs.zip) · [Three rounding cases](rounding.csv)

**Only public test backups and isolated regtest nodes were used.** The experiment measures whether a signer can recreate the original key pair and spend a coin locked to it. It does not evaluate production custody or establish the security of Falcon.

## Observations

| Key generation procedure | Backups 0–63 | Backups 64–127 | Combined |
|---|---:|---:|---:|
| Stock go-fn-dsa v0.2.0 | 0 | 0 | 0 |
| Go with 48 bytes only | 0 | 0 | 0 |
| Go with the submission sampler too | 3,838 | 3,835 | 7,673 |
| Development solver before rounding correction | 4,096 | 4,093 | 8,189 |
| Final pure Go compatibility path | 4,096 | 4,096 | 8,192 |
| Bouncy Castle 2.7.0 | 4,096 | 4,096 | 8,192 |
| Portable liboqs 0.17.0 restore | 4,096 | 4,096 | 8,192 |

Both sets contain 2,048 receive and 2,048 change paths. Every row compares a regenerated script against the original liboqs build. The final three paths through the code also compare the complete public key bytes, the x-only Schnorr keys and the programs. The test hashes each Falcon public key for the CSV. All 8,192 public key hashes, companion keys and commitments were unique.

The second set initially exposed three additional mismatches. Accumulating the signed 31-bit limbs in reference order and preserving binary64 rounding resolved those cases. The second set became part of development. Both final sets are regression tests. The before-correction column preserves the observed intermediate programs. The final script reruns the other controls, without rebuilding that discarded solver revision.

## Confirmations

The primary liboqs build created each set of funded scripts. For each signer, the harness allocated a distinct outpoint to each path. The three Falcon signers produced their own signatures. A common btcec signer provided BIP340 co-signatures after deriving the same companion keys. The Go implementation uses no liboqs or C# key material. Two nodes accepted the same blocks by direct submission with empty mempools.

| Run | Payments | Payment blocks | Records |
|---|---:|---:|---|
| Development set | 12,288 | 12 | [Block hashes](development.json) · [Log](development.log) |
| Second set | 12,288 | 12 | [Block hashes](validation.json) · [Log](validation.log) |

Each of the 24,576 distinct spends used 512 vB. The block count excludes funding and maturity blocks. Repeated trials and a second node do not increase the payment count. These results cover a walletless Windows x64 research build with Go 1.27.5, the .NET 10 SDK and the pinned liboqs builds. Other platforms, floating-point implementations and future releases require separate checks.

## Reading the data

Unzip `programs.zip` to obtain `programs.csv`. The first three fields are backup number, branch and unsigned index. The next three are SHA-256 of the Falcon public key, the x-only Schnorr key and the final witness program. The last four are the stock Go, width-only, sampler and intermediate solver programs. The two JSON reports include the funding transaction, per-block hashes, transaction counts and whole-block weights.

The [checksums](SHA256SUMS) cover these files. The [first](https://github.com/BerkanYildiz/litecoin/blob/694e9a26afbbc4764dea024ef49bbfebf99b7d6c/contrib/ltc-shrincs/pqdesc/profile/vectors.json) and [second](https://github.com/BerkanYildiz/litecoin/blob/694e9a26afbbc4764dea024ef49bbfebf99b7d6c/contrib/ltc-shrincs/pqdesc/profile/holdout.json) vector files pin independent digests of the ordered public key data. The earlier six-path test and the compatibility run both use the same liboqs receive and change commitments for backup zero.
