# Recovering Litecoin funds during a change of signature scheme

If quantum computers or AI-assisted cryptanalysis weaken a signature scheme, a wallet needs to find every affected coin, prove control of both replacement keys and keep watching old addresses. These are isolated regtest measurements from 14 December 2026. Never use these scripts with real coins.

## What the tests covered

Two fresh backups produced the same counts and sizes. Each run confirmed nine transactions in six blocks on a pair of Windows x64 nodes. Both nodes checked mempool acceptance before submission. The test compared each decoded transaction's virtual size and weight against the Python framework, confirmed the expected transaction IDs on both peers and compared the unspent outputs. The original, smaller recovery test also passed.

| Search per scheme and branch | Outputs found | Outputs missed |
|---|---:|---:|
| First 3 indices | 2 | 14 |
| First 20 indices | 2 | 14 |
| First 128 indices | 10 | 6 |
| First 256 indices | 16 | 0 |
| Stop at 20 consecutive empty indices using unspent outputs | 2 | 14 |
| Stop at 20 consecutive empty indices using block history | 4 | 12 |

These are controls on deliberately sparse payments. We applied the two stopping rules to the derived addresses after reading the unspent set and the short unpruned chain. Scanning 1,024 scripts recovered 29.9996 test LTC on 14 scripts. The harness tracks each outpoint separately. It supplies no payment list to the new signer.

Each rotation spent eight inputs and created one new hybrid output. Leaving ML-DSA-44 took 8,058 vB and leaving padded Falcon-512 took 3,720 vB. Both required Schnorr. The replacement spends paid a classical Taproot test receiver. A subsequent payment to the old Taproot address required a separate scan and the original key to sweep it. Each transaction paid a fixed 20,000 litoshi. Block production was manual. Run timestamps do not measure mainnet latency or throughput.

## Reproduction

See the [build and run instructions](https://github.com/BerkanYildiz/litecoin/blob/78687ece4a5df7a4e772abbae88f5e92df90b452/contrib/ltc-shrincs/comparison.md#rehearse-a-migration-across-both-hybrid-schemes), [test](https://github.com/BerkanYildiz/litecoin/blob/78687ece4a5df7a4e772abbae88f5e92df90b452/contrib/ltc-shrincs/discovery.py) and [paper](../litecoin-shrincs.pdf). The test ran against the existing walletless experimental Litecoin Core v24.0.1-rc2 build with Python 3.12.16 and two liboqs 0.17.0 builds. Each node used `-regtestpq=1 -acceptnonstdtxn=0`, with `-par=1` or `-par=3`. Both runs used separate test chains and port seeds. Fresh random keys, some indices and transaction IDs will differ.

| File | SHA-256 of local binary used |
|---|---|
| litecoind.exe | `45701813a24d43f745a2b71b565f50fa97c710de7e58bb6799116ae4f680598f` |
| Original signer liboqs.dll | `1872248874d619eebd55b1dc80056c4969bcf6e851dca9e204dad7e803ed58dc` |
| Restore signer liboqs.dll | `e6a4c1baa97510cf5fd6f59bf2f9031a2130897681cef834437605c10a4655eb` |

## Recorded results

- [First report](run1.json) and [test log](run1.log)
- [Second report](run2.json) and [test log](run2.log)
- [Earlier recovery test rerun](legacy.log)
- [Checksums](SHA256SUMS)

Reports contain public test data. Logs replace the local test directory with a placeholder. The two liboqs builds share code. This test assumes the recorded range covers all payments, the old key remains available and the user can still safely authorize the transfer. It does not cover recovery on independent wallet hardware, a lost backup, pruned chain history or an adversarial race.
