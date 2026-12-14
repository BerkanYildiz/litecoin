# Falcon public-key reconstruction on Litecoin regtest

This experiment asks whether a transaction spending distinct post-quantum keys can transmit less public-key data while retaining both Falcon and Schnorr signatures. It is an opt-in research format for transparent native v5 outputs. The ordinary full-key Falcon hybrid remains the default research candidate.

[Source revision](https://github.com/BerkanYildiz/litecoin/tree/2645cca9e7d77506864e2cd6d4ac793ef4b88029) · [Whitepaper](../litecoin-shrincs.pdf) · [Summary CSV](../figures/pq-reconstruction.csv) · [Build guide](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/comparison.md#try-public-key-reconstruction-for-distinct-falcon-inputs)

## Method

The signer keeps the 666-byte padded Falcon signature and 64-byte Schnorr signature. For a nonsingular Falcon signature, it derives and transmits the compressed first Falcon signature component. The node reconstructs the 897-byte public key, checks the output commitment, and invokes the ordinary Falcon and Schnorr verifiers. A singular signature transmits the full public key. The node rejects a full key when reconstruction is possible.

Three runs used fresh disposable keys on Windows x64, experimental Litecoin Core v24.0.1-rc2, Python 3.12.16 and the pinned liboqs 0.17.0 build. Each run confirmed 34 comparison blocks on two isolated regtest nodes. Each node had an empty mempool before block submission. Six transaction shapes contained 1, 2, 4, 8, 16 and 32 independent Falcon keys, all with one 34-byte output. Sixteen paired rounds each contained two 32-input payments per block. The test alternated the order of the encoding modes and which peer submitted first. The same key count and output shape were used in each pair. The private key and signed message changed between paired blocks.

## Measurements

| Independent inputs | Full-key v5 | Recovery mode median | Savings |
|---|---:|---:|---:|
| 1 | 512 vB | 441 vB | 71 vB |
| 8 | 3,720 vB | 3,224 vB | 496 vB |
| 32 | 14,718 vB | 12,598 vB | 2,120 vB |

Of 3,072 timed signatures, 120 used the full-key fallback. The other 2,952 transmitted 606 to 622 bytes of auxiliary data, median 614. The 3.9% fallback is an observation from these keys and messages.

| Validation setting | Full key median | Recovery mode median | Median paired increase |
|---|---:|---:|---:|
| 1 thread, 48 block pairs | 8.52 ms | 13.65 ms | 5.43 ms |
| 4 threads, 48 block pairs | 3.50 ms | 5.01 ms | 1.54 ms |

Connection time includes validation and node work. The medians above summarize the raw paired observations separately. They do not measure only the new polynomial arithmetic. The virtual byte savings are about 14 to 15% for these independent-key transactions. This comparison does not account for network relay, fees under demand, or slower hardware.

## Evidence and limits

- [Three JSON reports](run1.json), [second run](run2.json), and [third run](run3.json) contain block hashes, transaction sizes, fallback lengths and paired connection times. They also include public test transactions for one compact and one fallback proof.
- [Three test logs](run1.log), [second log](run2.log), and [third log](run3.log) record confirmation and rejection. [119 native tests](native-final.log) and a [fresh regtest run](final-smoke.log) passed after the final verifier change.
- [Checksums](SHA256SUMS) cover this directory. The [summarizer](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/summarize_reconstruct.py) validates the paired reports before writing the plotted CSV.

The test ran on a walletless build. The new mode has no built-in wallet, hardware signer, independent implementation, cryptographic audit, or mainnet activation. Its fallback and canonical encoding rules need independent review. A sufficiently capable quantum computer may attack Litecoin's existing curve signatures. These tests make no claim of a break against secp256k1 or any tested post-quantum scheme.
