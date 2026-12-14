# Litecoin regtest signer measurements

These tests check how a wallet can recover and review payments if quantum attacks or AI-assisted cryptanalysis weaken one signature scheme. The [whitepaper](../litecoin-shrincs.pdf) covers the design and limits on PDF pages 38–40.

[Source revision](https://github.com/BerkanYildiz/litecoin/commit/d9d2ca0c6434101ecdce7f97804bf766cf5dab49) · [Arm reproduction](../../../contrib/ltc-shrincs/pqdesc/arm/README.md) · [One-phrase test](../../../contrib/ltc-shrincs/pqdesc/profile/mnemonic.md)

| Reports | What they measure |
|---|---|
| [Summary](signer-memory.csv) | RAM, code and constants, transaction size and malformed packets by suite |
| [Original signer with review](signer-reference.json) | PQClean signing and transaction review |
| [Smaller signer with review](signer-review1.json) and [repeat](signer-review2.json) | Alternate Falcon signer and unchanged ML-DSA control, including full display text and witness IDs |
| [Smaller signer without review](compact02.json) | Cryptographic operations only, including key generation |
| [Original cryptographic operations](arm1.json) and [repeat](arm2.json) | Earlier comparison without transaction review |
| [Go and liboqs](native.json) and [portable restore](portable.json) | Desktop signing batches and recovery of change |

## Reading the results

Every run starts with a fresh private chain and the same public fixture. Transaction IDs repeat. Witness IDs distinguish different randomized signatures in the three review runs. Each review run confirmed the same eight payment plans on two nodes. Count each transaction shape once. Suites 0x1 and 0x81 use ML-DSA-44, 0x2 and 0x82 use padded Falcon-512. Bit 0x80 requires Schnorr.

The review reports list 16 malformed packets per one-input case and 17 per eight-input case, for 132 per run. Separate state checks cover cancellation, replays, wrong keys and mutations. All tests passed. Byte counts combine writable sections with the largest observed stack overwrite. The code column includes read-only constants. Neither the stack estimate nor the tested budgets measure physical wallet requirements. Emulator wall times include host overhead and cannot predict hardware speed.

Windows x64, Python 3.12.16, Go 1.27.5, liboqs 0.17.0, Zig 0.14.1, Unicorn 2.1.4 and pyelftools 0.32. The build instructions pin both C source revisions. No user seed, real funds or physical signing device was used.
