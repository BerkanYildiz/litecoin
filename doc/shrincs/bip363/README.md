# Draft BIP 363 and interrupted signing

[Litecoin research branch](https://github.com/BerkanYildiz/litecoin/tree/563953e752c67af29b002fb62b362bb277a2010d) · [Whitepaper](../litecoin-shrincs.pdf) · [Combined recovery data](../figures/recovery.csv)

A wallet migrating away from cryptography weakened by quantum attacks or AI-assisted cryptanalysis must still work after an interrupted payment. The [recovery benchmark](../../../contrib/ltc-shrincs/pqdesc/README.md#interrupted-signing-and-wallet-recovery) measures that cost on two isolated regtest nodes per run. This is a research comparison on Windows x64, with Python 3.12.16 and liboqs 0.17.0. No production wallets or hardware devices took part.

## Evidence

- [First](run1.csv), [second](run2.csv) and [third](run3.csv) run, each on a fresh chain. The corresponding logs record 21 spends per run. Every run used new keys. Earlier exploratory runs are excluded. The first two runs overlapped. Timings are diagnostic and omit key recovery.
- [Five depth boundaries](boundary.log) against the reference signer. The old encoding adds one zero at depth 33 and four at depths 64, 65 and 255. Core and Python rejected these four old encodings. Depth 32 had no change. Both nodes accepted the five current signatures in one block.
- [Original unbroadcast payment](legacy.log), [native encrypted wallet comparison](wallet.csv) and [19 v4 payments](allspends.csv). Each file comes from a separate functional test.
- [Native test report](units.log) from a focused build with 119 cases covering script, transaction, PSBT and SHRINCS tests. The script fixture was bitcoin-core/qa-assets blob `6a69755a5e53f4212f265374e14f590dcbf86496`. The two regtest builds also passed the original v3 functional test with and without wallet support. The complete Core suite was outside this run.

All logs omit the local temporary directory. Files use LF line endings. The archive's [checksums](../SHA256SUMS) cover these files and the PDF.

## Reproduce the boundary check

From the repository root, follow the [build and reference signer instructions](../../../contrib/ltc-shrincs/README.md#reproduce-the-signatures). The test requires the pinned BIP 363 signer. Skip unused positions on disposable keys to reach the selected depths. No signing position signs two messages.

```sh
python3 doc/shrincs/bip363/boundaries.py --configfile="$PWD/test/config.ini" --reference="$refdir/shrincs.py" --descriptors
```
