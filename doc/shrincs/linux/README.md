# Linux benchmarks and independent wallet recovery checks

**Goal.** Keep LTC spendable if quantum attacks or AI-assisted cryptanalysis weaken one signature scheme. For the [proposed migration](../README.md#goal-and-design-requirements) to work, a replacement wallet must restore both keys for a hybrid payment, and ordinary nodes must be able to verify both signatures. These Linux tests measure recovery and the cost of verification.

[Research supplement (PDF)](litecoin-pq-linux-recovery.pdf) · [Updated paper](../litecoin-shrincs.pdf) · [Public fixtures and reproduction guide](https://github.com/BerkanYildiz/litecoin/tree/a3ff0fbbbf856105a39ccc9f4f934e7834517da9/contrib/ltc-shrincs/interop)

**Regtest only. Never send real LTC to these scripts.** The node code under test is [7f71853](https://github.com/BerkanYildiz/litecoin/commit/7f71853ad9dcd625e3831731fb643492205d768d). The [fork workflow and test tools](https://github.com/BerkanYildiz/litecoin/compare/7f71853ad9dcd625e3831731fb643492205d768d...a3ff0fbbbf856105a39ccc9f4f934e7834517da9) are separate from the upstream change.

**Later Windows tests.** [Bouncy Castle restored all six Falcon hybrids](../recovery/README.md). Go verified the six confirmed signatures with the supplied keys and rejected them with its own backup-derived keys. A [separate Windows study](../falcon-v1/README.md) recovered all 8,192 Falcon hybrid keys with a modified Go generator, Bouncy Castle and liboqs. The Linux measurements here use the original Go generator.

## What restored successfully

Both implementations verified ML-DSA-44 and padded Falcon-512 signatures, alone and with Schnorr. The six ML-DSA hybrid receive and change addresses derived from one public test backup matched, and the Go signer spent all six outputs created with liboqs. Neither signer needed a counter. The same test matched all six Falcon Schnorr keys but **none of the six Falcon hybrid addresses**. The Go and liboqs key generators consumed different amounts of the same input, 32 and 48 bytes respectively. No recovery spend was attempted against a mismatched key.

The original paper tested two builds of liboqs with the same derivation method. Here the second signer independently derives keys, constructs the message for one transaction template and verifies signatures. For this wallet experiment, ML-DSA-44 + Schnorr has stronger evidence of portable recovery. Padded Falcon-512 + Schnorr keeps a size advantage at 512 vB versus 1,054 vB. A portable Falcon backup still needs an exact key-generation specification and matching recovery vectors. These tests cover one public backup and do not establish interoperability between production wallets.

The [second run](https://github.com/BerkanYildiz/litecoin/actions/runs/48987276897) replayed the same 14 Windows-generated spends on both Linux hosts, then generated fresh spends on each. Two Windows nodes subsequently [replayed both Linux sets](48987276897/windows-replay.txt). Each set has eight comparison spends and six recovered spends. Go checks the key commitment, spend digest and signatures using the [test code](https://github.com/BerkanYildiz/litecoin/blob/a3ff0fbbbf856105a39ccc9f4f934e7834517da9/contrib/ltc-shrincs/interop/main.go). The C++ nodes validate each spend through mempool admission and block processing on separate nodes. Independent SQIsign and SHRINCS verification are outside this check.

## Verification time in microseconds

Each cell is the median of 21 batch means, with one warmup batch excluded. Hybrid measurements include both signatures over the same precomputed message. The two x86-64 jobs used different processors, so each column reports one job. The PDF charts the first pair.

| Scheme | AMD EPYC 9V74 | Arm N2, first | Intel Xeon 8573C | Arm N2, repeat |
|---|---:|---:|---:|---:|
| ML-DSA-44 | 15.42 | 37.87 | 18.42 | 37.81 |
| ML-DSA-44 + Schnorr | 55.82 | 76.71 | 55.55 | 77.03 |
| Padded Falcon-512 | 33.77 | 24.90 | 39.45 | 24.96 |
| Padded Falcon-512 + Schnorr | 73.71 | 63.54 | 78.35 | 64.36 |
| SQIsign I | 4,020.90 | 4,341.31 | 4,076.71 | 4,506.35 |
| SQIsign I + Schnorr | 3,931.86 | 4,532.76 | 4,101.13 | 4,533.85 |
| SHRINCS, depth 1 | 14.90 | 16.20 | 19.00 | 16.49 |
| SHRINCS, depth 9 | 15.27 | 16.90 | 19.70 | 17.19 |
| SHRINCS, stateless | 91.99 | 103.08 | 119.81 | 104.61 |

The ML-DSA hybrid verified faster on both x86-64 hosts. The Falcon hybrid verified faster on both Neoverse-N2 hosts. These are native hosted four-vCPU VMs running Ubuntu 24.04, Clang 18.1.3 and liboqs 0.17.0. CPU models, optimized implementations, compiler flags and VM scheduling affect the results. Different keys and signature randomness can also shift timings. Small-device performance and initial synchronization remain unmeasured.

## Reproduce the results

The [first run](https://github.com/BerkanYildiz/litecoin/actions/runs/48985704375) added only the CI workflow. The [repeat](https://github.com/BerkanYildiz/litecoin/actions/runs/48987276897) added the independent test harness. The [workflow](https://github.com/BerkanYildiz/litecoin/blob/a3ff0fbbbf856105a39ccc9f4f934e7834517da9/.github/workflows/research.yml) runs on pushes to the fork's `pq/validation-shrincs` branch. A future PR revision must be brought onto that branch for another run. All four jobs passed 1,184 native tests each and reproduced all 19 [size and policy rows](spends.csv) byte for byte.

| Run | x86-64 archive | ARM64 archive | Native test excerpts |
|---|---|---|---|
| First | [AMD](48985704375/pq-x86_64.zip) | [Arm](48985704375/pq-aarch64.zip) | [x86-64](48985704375/x86_64-native.txt) · [ARM64](48985704375/aarch64-native.txt) |
| Repeat | [Intel](48987276897/pq-x86_64.zip) | [Arm](48987276897/pq-aarch64.zip) | [x86-64](48987276897/x86_64-native.txt) · [ARM64](48987276897/aarch64-native.txt) |

The ZIP files preserve the original workflow artifacts. The [manifest](archives.csv) records the source commit and SHA-256 digest of each. Each archive contains CPU and provider information, raw timing batches, spend sizes, block rows and functional logs. The repeat archives include fresh public witnesses. The native test step ran after upload, so the linked excerpts record its result separately.

Run `python3 summarize.py` from this directory to check the four digests and regenerate [all 1,764 timing batches summarized by operation](timings.csv) and [32 paired block measurements](blocks.csv). Use `sha256sum -c SHA256SUMS` to check the full supplement. Each job measured one block per workload and 17,050 payments in total. The four jobs covered 68,200 payments. Each row times the same block with one then four script-check threads or the reverse. The benchmark reuses a key per mode, excludes signing and relay, and samples each workload once per job. It does not measure sustained throughput or set a production resource budget.
