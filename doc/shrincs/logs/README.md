# Regtest test logs for [`7283db4`](https://github.com/BerkanYildiz/litecoin/commit/7283db4dab269ab308bf80ed93b43243e82b6adf)

The comparison ran on Windows 11 with GCC 16.2.0 on a Xeon E3-1245 v5. Machine-specific paths have been shortened. The [build guide](../../../contrib/ltc-shrincs/comparison.md) describes the walletless build and test selection.

- [19 confirmed v4 spends](pq-test.txt) and [4 SHRINCS spends](shr-test.txt)
- [60 selected native cases](expanded.txt), [startup restrictions](gate.txt), [v3 without liboqs](offshr.txt) and [public vector reproduction](regen.txt)
- [CLTV](feature_cltv.txt), [NULLDUMMY](feature_nulldummy.txt), [CSV activation](feature_csv_activation.txt) and [SegWit P2P](p2p_segwit.txt)
- [Library and SHA-256 dispatch](bench-info.txt), [raw timings](../figures/pq-batches.csv), [summary](../figures/pq-summary.csv) and [sizes](../figures/pq-spends.csv)

The [downloadable archive](../benchmarks.zip) includes the data, test logs, build guide and file checksums. The [paper](../litecoin-shrincs.pdf) separates this run from historical SHRINCS timings. See [SHA-256 checksums](../SHA256SUMS) for the published artifacts.
