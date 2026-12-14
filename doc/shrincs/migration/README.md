# Grouped hybrid spending and migration on Litecoin regtest

If a quantum computer or AI-assisted cryptanalysis weakens a signature scheme, a wallet needs to identify affected coins and move them while the owner still controls the old keys. This directory records the experiments behind sections 23 through 26 of the [whitepaper](../litecoin-shrincs.pdf).

[Exact source revision](https://github.com/BerkanYildiz/litecoin/tree/e076b495032368f3e908928fbcb64197aac8c622) · [Build and test commands](https://github.com/BerkanYildiz/litecoin/blob/e076b495032368f3e908928fbcb64197aac8c622/contrib/ltc-shrincs/comparison.md#share-one-hybrid-proof-across-adjacent-v5-inputs) · [Paired results](../figures/pq-groups.csv) · [Checksums](SHA256SUMS)

## Test environment

14 December 2026, Windows x64, experimental walletless Litecoin Core v24.0.1-rc2, Python 3.12.16 and two builds of liboqs 0.17.0. Two nodes used `-regtestpq=1 -acceptnonstdtxn=0` with `-par=1` and `-par=3`. Rehearsals ran in sequence on fresh chains. Each group test checked that standard policy rejected a v5 spend with the switch off and accepted it with the switch on. The isolated test signer generated disposable keys.

| Binary | SHA-256 |
|---|---|
| litecoind.exe | `eeef5da668c33723d5ef7f5cb02e4dfe9d7544d79cb562d9180657b6e20e9aba` |
| Primary liboqs.dll | `1872248874d619eebd55b1dc80056c4969bcf6e851dca9e204dad7e803ed58dc` |
| Recovery liboqs.dll | `e6a4c1baa97510cf5fd6f59bf2f9031a2130897681cef834437605c10a4655eb` |

## Three measured runs

| Run | Individual and shared proofs | Automatic migration and policy rotation |
|---|---|---|
| 1 | [CSV](groups1.csv) · [log](groups1.log) | [JSON](wallet1.json) · [log](wallet1.log) |
| 2 | [CSV](groups2.csv) · [log](groups2.log) | [JSON](wallet2.json) · [log](wallet2.log) |
| 3 | [CSV](groups3.csv) · [log](groups3.log) | [JSON](wallet3.json) · [log](wallet3.log) |

Run `python3 summarize.py` here to check the measurements and emit the paired CSV. For each shape, the signer timings are medians over three observations in each of three runs. They include Python, Schnorr and liboqs. Each run confirmed 36 transactions and checked 30 negative cases including 12 invalid blocks. The peer received the complete block with an empty mempool. Block template sigop costs and policy sizes matched expectations. The group benchmark uses a fixed fee per input, so vB savings are a comparison at equal fee rates.

With one 34-byte output, the measured weight in WU was 214 + 165 per input + 3,837 per full ML-DSA-44 hybrid proof or 1,668 per full padded Falcon-512 hybrid proof. The 165 WU include the empty witness count. A sequence of different scripts requires as many proofs as inputs. Reusing an address solely to reduce fees would weaken payment privacy.

## Migration results

Each run quoted and confirmed four approved transfers at two litoshi per virtual byte. All 12 fees matched. Each report also checks a separate competing spend. Each run terminated the signer after the journal commit, restarted a node, restored from the saved plan, replaced a one-block branch with a two-block branch, confirmed the original transaction again, reopened an older backup without the journal, recovered a late payment, and switched hybrid algorithms in both directions. The original fixture and known birth height were available.

| Stage | Size | Fee in litoshi | Median preview | Median preparation |
|---|---:|---:|---:|---:|
| Mixed payment and ML-DSA change | 3,876 vB | 7,752 | 155.92 ms | 252.36 ms |
| To Falcon with late deposit | 1,112 vB | 2,224 | 260.92 ms | 268.07 ms |
| To ML-DSA | 512 vB | 1,024 | 309.41 ms | 316.43 ms |
| Back to Falcon | 1,054 vB | 2,108 | 342.06 ms | 392.76 ms |

Restored wallet opening took a median 2,326.24 ms. Resuming the saved transfer took 163.06 ms. Preparation includes a second preview, signing, node preflight and committing to SQLite. Elapsed times include local RPC calls and short history scans at different chain heights. The samples are too small for general latency claims. A signer exit differs from a power failure during a disk write. Both library builds share source code.

## Regression evidence

- [118 selected native test cases](native5.log) and [network gating](gate5.log).
- [v3 SHRINCS](post3.log) and [v4 regression](post4.log) with [19 unchanged spend rows](post4.csv).
- [Earlier sparse discovery and rotation](postdisc.log) with [the full result](postdisc.json).

Logs replace the local test-directory path with a placeholder. Regtest only. This experiment provides no production custody, hardware wallet integration or security audit. An older node can accept these scripts without enforcing their signatures.
