# Earlier measurements and review notes

This is a historical copy of the technical discussion in [Litecoin draft 1179](https://github.com/litecoin-project/litecoin/pull/1179) at [a7266ab](https://github.com/BerkanYildiz/litecoin/commit/a7266ab84325102523599fac5b42d265fd5b45ab). It preserves the benchmark tables, test commands and links to the builds that produced them.

**Recovery has changed since this run.** The random addresses described below still need a backup that contains their keys. For newly derived addresses, see [Spending from an older wallet backup](README.md#spending-from-an-older-wallet-backup) and the [current test instructions](../../contrib/ltc-shrincs/pqdesc/README.md#native-custody-and-qt-approval).

---

**Goal.** Keep owners in control of their LTC even if quantum computers or AI-assisted cryptanalysis make one signature scheme unsafe.

An ideal upgrade would prevent a forged signature from authorizing a payment, let owners choose when to migrate and let them recover a wallet without tracking a signing counter. Small balances should remain affordable to move, ordinary nodes should be able to verify full blocks, and owners should have a way to upgrade again.

This RFC tests one part of that design on regtest. A hybrid payment requires both a Schnorr signature and a post-quantum signature. The [design requirements](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/doc/shrincs/README.md#goal-and-design-requirements) explain how to judge the results and what still needs testing.

> **Regtest only. Never send real LTC to these scripts.** This draft changes no mainnet rules and gives existing outputs no additional protection. Nodes without the experimental rules can accept spends without checking the new signatures.

## Why prepare now?

**Quantum computers.** Litecoin’s ECDSA and Schnorr signatures both rely on `secp256k1`. A sufficiently capable quantum computer running [Shor’s algorithm](https://bips.dev/360/#motivation) could recover a private key from an exposed public key. Some public keys are visible long before a payment. Others become visible when the owner spends. A migration would take time to review, deploy and adopt across nodes, wallets, exchanges and hardware signers.

**AI-assisted cryptanalysis.** AI models can help researchers discover mathematical weaknesses in cryptography. A discovery that weakens a signature scheme could shorten the time available to migrate, even before a large quantum computer exists. In their [December 5 joint statement](https://openai.com/index/joint-statement-recent-advances-cryptography/), OpenAI and Anthropic reported weaknesses in deployed cryptography. They reported no break of `secp256k1` and said their findings do not affect NIST’s post-quantum standards.

## How the hybrid rule would protect a payment

A hybrid output commits to the chosen scheme and both public keys. The [regtest verifier](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/src/script/regtest_pq.cpp) requires **both Schnorr and the selected post-quantum signature** on the same payment.

- If `secp256k1` becomes vulnerable, the post-quantum signature is still required.
- If new research weakens the post-quantum scheme first, the Schnorr signature is still required.

That protection depends on the other scheme remaining secure and the wallet and verifier enforcing the rule correctly. A compromised wallet that exposes both keys defeats it. A legitimate owner also needs to recover **both** keys from backup. That is why the recovery tests below include actual spends.

Building on [Litecoin issue #1104](https://github.com/litecoin-project/litecoin/issues/1104#issuecomment-7499403569), this PR tests three native witness versions on regtest (v3, v4 and v5). It compares ML-DSA-44, padded Falcon-512 and SQIsign Level I with and without Schnorr, alongside compact and stateless SHRINCS. The tests measure transaction size, validation cost and wallet recovery. They cannot establish that a scheme will withstand future cryptanalysis.

[Whitepaper (41-page PDF)](https://github.com/BerkanYildiz/litecoin/blob/6a1012ed710f76a69729730cd55a1d953579c90b/doc/shrincs/litecoin-shrincs.pdf) · [Paper and thirteen figures](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/doc/shrincs/README.md) · [Build guide](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/contrib/ltc-shrincs/comparison.md) · [Recovery tests](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/contrib/ltc-shrincs/pqdesc/README.md) · [PSBT and earlier recovery logs](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/recovery/results.txt)

## Native regtest custody and Qt approval

If quantum attacks or AI-assisted cryptanalysis weaken one signature scheme, can a Core user move funds to another hybrid and spend them after restoring a backup? The [native wallet](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/src/wallet/regtestpq.cpp) now generates ML-DSA-44 or padded Falcon-512 keys alongside Schnorr, encrypts the pair under the wallet master key and checks both signatures before returning the address.

**Back up the wallet after each new address and before funding it.** These keys are random. They require no signing counter, but neither a seed nor an earlier backup can reproduce them. Both keys share one wallet, so compromising the unlocked wallet can expose both. The storage format still needs independent review and crash testing.

The [Qt dialog](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/src/qt/regtestpqdialog.cpp) lists addresses and confirmed available balances. It previews a sweep between two native addresses in one encrypted SQLite descriptor wallet. Users review both full addresses, the amount after fees, input count and size. Core rebuilds the exact PSBT before signing. Ordinary automatic coin selection excludes these outputs. The [RPC](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/src/wallet/rpc/regtestpq.cpp) returns signed hex. Qt broadcasts only after confirmation.

| Confirmed on both regtest nodes | Inputs | Serialized bytes | Policy vB | Fee at 10 litoshis/vB |
|---|---:|---:|---:|---:|
| Restored ML-DSA to Falcon | 2 | 7,813 | 2,055 | 20,550 litoshis |
| Falcon to ML-DSA after a passphrase change | 1 | 1,765 | 512 | 5,120 litoshis |
| Qt ML-DSA to Falcon | 1 | 3,934 | 1,054 | 10,540 litoshis |
| Restored Qt backup, Falcon to ML-DSA | 1 | 1,765 | 512 | 5,120 litoshis |

The [Windows functional test](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/contrib/ltc-shrincs/pqdesc/native_wallet.py) drove Qt offscreen. Editing the fee invalidated the preview. Cancelling left the wallet locked and the mempool empty. After creating a Falcon address in Qt the test used the standard backup RPC, approved the payment, restored that backup and spent the received funds. Core refused to sign with a changed preview, a newly locked coin or a damaged source or destination record. The existing watch-only migration, wallet encryption and backup tests also passed.

[Reproduce the tests](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/contrib/ltc-shrincs/pqdesc/README.md#native-custody-and-qt-approval) · [Measurements](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/doc/shrincs/figures/pq-native-wallet.csv) · [Qt preview](https://github.com/BerkanYildiz/litecoin/blob/6a1012ed710f76a69729730cd55a1d953579c90b/doc/shrincs/native-wallet/review.png) · [Confirmation](https://github.com/BerkanYildiz/litecoin/blob/6a1012ed710f76a69729730cd55a1d953579c90b/doc/shrincs/native-wallet/confirmation.png) · [Broadcast result](https://github.com/BerkanYildiz/litecoin/blob/6a1012ed710f76a69729730cd55a1d953579c90b/doc/shrincs/native-wallet/sent.png)

## Preparing a migration in a watch-only Core wallet

A quantum attack or AI-assisted cryptanalysis could leave owners little time to move funds. This [wallet test](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/contrib/ltc-shrincs/pqdesc/wallet_migration.py) checks whether an owner can recover the deposit history, review the fee and change signature schemes while the original keys still work.

The Windows build enabled SQLite descriptor wallets and the regtest PQ rules. An ordinary Core wallet transferred one test LTC to each of two hybrid addresses. An isolated signer restored 12 public key pairs with a second build of liboqs 0.17.0. Core's `getregtestpqinfo` derived the addresses and checksummed watch descriptors. A fresh wallet found both deposits and `walletcreatepqmigrationpsbt` prepared an unsigned sweep. Reopening the wallet reproduced the preview. A second restore found the Falcon output on the change branch.

| Confirmed transfer | Unsigned PSBT v0 / v2 | Signed PSBT v0 / v2 | On chain | Fee at 10 litoshis/vB |
|---|---:|---:|---:|---:|
| ML-DSA-44 and Falcon inputs to Falcon | 2,616 / 2,653 B | 5,864 / 5,901 B | 1,513 vB | 15,130 litoshis |
| Falcon input to ML-DSA-44 | 1,132 / 1,161 B | 1,879 / 1,908 B | 512 vB | 5,120 litoshis |

Every input and destination also required Schnorr. Core finalized both packet formats for each transfer. Two nodes confirmed the two distinct transactions. The signer reconstructed the approved payment using UTXOs from a separate node. It rejected a changed amount, destination or fee. The wallet excluded locked and unconfirmed outputs and rejected unknown scripts. The harness supplied approval in code.

The RPCs require `--enable-regtest-pq` and `-regtestpq`. In this watch-only test Core watches public scripts. The external signer holds the backup and private keys. The sweep links inputs and leaves approval and broadcast to the caller. This run used full history, three receive and three change indices per scheme, and transparent v4 hybrids. It leaves v5, MWEB and hardware signing for separate tests.

[Build and run the wallet test](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/contrib/ltc-shrincs/pqdesc/README.md#preparing-a-migration-in-a-core-descriptor-wallet) · [Measured packet sizes and fees](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/doc/shrincs/figures/pq-core-wallet.csv) · [Whitepaper section](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/doc/shrincs/README.md#preparing-a-migration-in-litecoin-core)

## Compact Falcon proof for independent keys

The grouped v5 rule saves space when adjacent inputs share exactly one script. A wallet issuing fresh addresses needs one proof for each distinct key. The new [public-key reconstruction experiment](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/falcon_reconstruct.py) tests a separate `0x84` Falcon + Schnorr mode described in the [Falcon specification](https://falcon-sign.info/falcon.pdf#page=50).

The signer transmits a compressed first Falcon signature component. The node reconstructs the public key from it, the existing signature and the signed message, checks the output commitment, and runs the ordinary padded Falcon and Schnorr verifiers. When the second signature component is singular, the signer sends the entire key. The node accepts the full-key fallback only for that condition. This changes neither the signature algorithm nor the earlier v4 and grouped v5 rules.

| Distinct Falcon inputs | Full-key v5 | Reconstruction median | Saving |
|---|---:|---:|---:|
| 1 | 512 vB | 441 vB | 71 vB |
| 8 | 3,720 vB | 3,224 vB | 496 vB |
| 32 | 14,718 vB | 12,598 vB | 2,120 vB |

**Fallback and node cost.** The full-key fallback occurred in 120 of 3,072 timed signatures across three runs. Forty-eight paired blocks per thread setting had a median connection time of 8.52 ms for full keys and 13.65 ms for reconstruction with one verifier thread. With four threads, the medians were 3.50 and 5.01 ms. Connection timings include other node work and come from one Windows x64 host.

![Falcon public-key reconstruction results](https://raw.githubusercontent.com/BerkanYildiz/litecoin/2645cca9e7d77506864e2cd6d4ac793ef4b88029/doc/shrincs/figures/pq-reconstruction.svg)

[Raw blocks and checksums](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/reconstruction/README.md) · [Paired summary CSV](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/doc/shrincs/figures/pq-reconstruction.csv) · [Verifier](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/src/script/regtest_falcon.h)

Three runs confirmed 102 comparison blocks on two isolated nodes. The final build passed 119 selected native tests and another fresh regtest run. The compact mode saved about 14–15% in the measured distinct-key transactions while increasing verification work. I would retain the full-key Falcon hybrid as the default research candidate and put this format through independent cryptographic and resource review before considering deployment.

## Sharing a hybrid proof and migrating a wallet

If cryptanalysis shortens the time owners have to move funds, two practical questions matter. How many signatures must a wallet place on chain, and what happens if a transfer is interrupted?

The new native v5 experiment groups **adjacent inputs with identical previous scripts**. The first input of a run supplies both signatures. The rest must have empty witnesses. Separate key and spending tags bind the v5 program and the leader's BIP341 default digest. The digest covers all input outpoints, amounts, scripts, sequences and outputs. A different script starts a new run. Every run leader must verify. V4 still checks every input.

| Eight inputs and one output | Individual v4 | One v5 run | Two v5 runs of four | Eight distinct scripts |
|---|---:|---:|---:|---:|
| ML-DSA-44 + Schnorr | 8,058 vB | 1,343 vB | 2,302 vB | 8,058 vB |
| Falcon-padded-512 + Schnorr | 3,720 vB | 801 vB | 1,218 vB | 3,720 vB |

**Limits.** Eight alternating inputs using two scripts still need eight proofs. A wallet can order existing matching inputs before signing. It should keep issuing fresh addresses for privacy. This rule cannot aggregate unrelated keys. The provisional cost is 33 sigop units for a full proof and one for each empty follower. The test excludes MWEB transactions and HogEx.

**Wallet migration.** The [external wallet](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/migration.py) scans 160 scripts across Taproot and four hybrid policies. It selects affected coins, quotes a fee, checks an explicit approval, signs, preflights and commits the signed bytes to SQLite before relay. The test approves disposable transactions in code. The Core wallet tests above cover transparent v4 hybrids.

- The 14-input payment with ML-DSA change took 3,876 vB. At two litoshi per vB, all 12 approved quotes across three runs matched the node. Median first preview and preparation took 156 ms and 252 ms respectively.
- We terminated the signer, restarted a node and resumed from the journal. A longer competing chain then removed the confirmation. The original transaction returned to the mempool and confirmed again. A separate restore without the journal refused to proceed during untracked mempool activity.
- After confirmation, the original backup and known birth height recovered the funds without the journal. The wallet picked up a late Taproot deposit and rotated ML-DSA → Falcon → ML-DSA → Falcon with fresh change. Conflicting sweeps, a classical target and unknown suites were refused. An additional algorithm would need new consensus rules.

**Validation.** Three fresh Windows x64 runs confirmed 108 benchmark spends. Each run checked 30 negative cases including 12 invalid blocks. A second node verified the benchmark block with an empty mempool. All 118 selected native tests and the v3, v4 and sparse recovery regressions passed. The v4 comparison CSV remained byte-identical. These are small, unpruned regtest chains with two builds of liboqs 0.17.0.

[Results and logs](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/migration/README.md) · [Paired CSV](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/doc/shrincs/figures/pq-groups.csv) · [Grouped spend test](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/groups.py) · [Migration test](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/migration_test.py)

![Effect of input order on grouped hybrid spends](https://raw.githubusercontent.com/BerkanYildiz/litecoin/2645cca9e7d77506864e2cd6d4ac793ef4b88029/doc/shrincs/figures/pq-groups.svg)

## Can owners move twice and still find their funds?

If a quantum attack or AI-assisted cryptanalysis weakens a scheme, wallets have to find the affected coins before they can move them. The [new regtest](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/discovery.py) transfers a Taproot coin into both hybrids, makes two payments with change, closes the signer, restores from a backup and moves each balance to the other scheme on a new seed. Both replacement keys then authorize payments.

**Two runs, nine confirmed transactions per run, two nodes.** A fresh process derived 1,024 scripts from the seed, network, v1 derivation rules, schemes, branches and range. It received no funded paths or transaction IDs. Deliberately sparse payments left **16 unspent outputs on 14 scripts**. A search that stopped after 20 unused indices found 2 outputs using the unspent set and 4 using block history. Scanning the declared range recovered all 16, including change and repeated deposits. These counts describe the fixture. The test cannot establish completeness beyond that range.

![Outputs recovered with fixed ranges and a 20-address stopping rule](https://raw.githubusercontent.com/BerkanYildiz/litecoin/2645cca9e7d77506864e2cd6d4ac793ef4b88029/doc/shrincs/figures/pq-discovery.svg)

| Each rotation spent eight inputs and created one output | Virtual bytes |
|---|---:|
| ML-DSA-44 + Schnorr to padded Falcon-512 + Schnorr | 8,058 |
| Padded Falcon-512 + Schnorr to ML-DSA-44 + Schnorr | 3,720 |

**Late deposit.** The proof payments went to a disposable classical Taproot receiver. It paid the original Taproot address again. Both hybrid scans showed zero. Watching the original script revealed the deposit and the original key could still sweep it to a new hybrid. A wallet should keep monitoring older policies and show which coins still rely on them.

[Reports, logs and checksums](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/discovery/README.md) · [Test instructions](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/contrib/ltc-shrincs/comparison.md#rehearse-a-migration-across-both-hybrid-schemes) · [Deployment experience](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/doc/shrincs/README.md#what-changed-after-deployment)

Both builds used liboqs 0.17.0 on Windows x64. The test assumed access to the original key, fixed fees and manually mined blocks. The remaining work includes stale backups, interrupted migrations, independent implementations and chain reorganizations.

## Can another wallet recover both keys?

A backup has to reproduce the exact keys that protect a funded output. Knowing how to verify someone else’s signature is insufficient. I tested this with the Falcon-512 and Schnorr hybrid.

**Each of three Falcon implementations restored all 8,192 keys and signed 8,192 separate payments.** I used 128 public test backups, two branches per backup and 32 indices per branch. The indices include the signed 32-bit boundary and `0xffffffff`. I compared the complete 897-byte Falcon key, the x-only Schnorr key and the v4 witness program against the original liboqs funding data.

| Falcon generator | Exact recoveries | Confirmed payments |
|---|---:|---:|
| liboqs 0.17.0, portable restore build | 8,192 / 8,192 | 8,192 |
| Bouncy Castle 2.7.0 | 8,192 / 8,192 | 8,192 |
| Pure Go compatibility implementation | 8,192 / 8,192 | 8,192 |
| Unmodified go-fn-dsa v0.2.0, control | 0 / 8,192 | None attempted |

Each signer spent a different outpoint for every path. A common btcec signer supplied the Schnorr co-signatures. Two isolated nodes accepted the same 24 payment blocks across two regtest runs. That gives **24,576 distinct payments at 512 vB each**, counting each transaction once. The harness submitted blocks directly. This part of the study measures recovery and block acceptance. It does not measure mempool relay.

[Recovery specification and test commands](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/pqdesc/profile/README.md) · [First vectors](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/pqdesc/profile/vectors.json) · [Second vectors](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/pqdesc/profile/holdout.json) · [Counts, logs and block hashes](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/falcon-v1/README.md) · [All 8,192 paths (CSV in ZIP)](https://raw.githubusercontent.com/BerkanYildiz/litecoin/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/falcon-v1/programs.zip)

### Why Go needed a separate generator

Two Falcon generators can produce valid keys from the same backup and select different public keys. A wallet must recreate the particular key committed to by the funded output. The [profile](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/pqdesc/profile/README.md) fixes the path encoding, 48-byte input, SHAKE256 stream, polynomial sampling, candidate rejection, NTRU reduction and rounding order. Only key generation is deterministic. Signing retains its normal randomness.

![Cumulative changes to Go key generation and exact recovery counts](https://raw.githubusercontent.com/BerkanYildiz/litecoin/2645cca9e7d77506864e2cd6d4ac793ef4b88029/doc/shrincs/figures/pq-falcon-profile.svg)

Giving Go all 48 bytes still yielded **zero matches**. Matching the sampler brought that to **7,673**. Matching the solver schedule brought it to **8,189**. The [last three cases](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/falcon-v1/rounding.csv) depended on the order in which the solver accumulated the 31-bit limbs of large integers. Matching the reference order reproduced all three.

The [Go build](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/pqdesc/profile/go/build.py) adds this compatibility path to a temporary copy of go-fn-dsa v0.2.0 and keeps the original generator for comparison. Both datasets are now regression tests because the second informed the rounding fix. These results cover known paths on Windows x64 with pinned versions of the padded Falcon submission scheme. Fresh vectors, other architectures, independent wallets and a security review remain open. No node rule changed.

<details>
<summary>Original six-path comparison and signature verification</summary>

Bouncy Castle reproduced all six funded addresses from the first backup. With the message and signature held fixed, the Go verifier accepted all six signatures with the supplied public keys and rejected all six with the keys regenerated by stock Go. All six Schnorr keys matched. Verification starts with an existing key. Recovery must reconstruct that key from the backup.

![Verification with the supplied and locally derived Falcon keys](https://raw.githubusercontent.com/BerkanYildiz/litecoin/2645cca9e7d77506864e2cd6d4ac793ef4b88029/doc/shrincs/figures/pq-falcon-recovery.svg)

[go-fn-dsa v0.2.0](https://github.com/pornin/go-fn-dsa/blob/v0.2.0/fndsa/kgen.go) read 32 of the 48 bytes offered. [liboqs](https://github.com/open-quantum-safe/liboqs/blob/0.17.0/src/sig/falcon/pqclean_falcon-padded-512_clean/pqclean.c) and the [Bouncy Castle fixture](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/pqdesc/falcon/Program.cs) used all 48. The larger comparison above isolates the effect of this difference.

[Six confirmed witnesses](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/recovery/falcon.json) · [Go verification test](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/recovery/falcon_recovery_test.go) · [Reproduction steps](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/recovery/README.md) · [Previous Go vectors](https://github.com/BerkanYildiz/litecoin/tree/a3ff0fbbbf856105a39ccc9f4f934e7834517da9/contrib/ltc-shrincs/interop)

</details>

[Changes since the six-path comparison](https://github.com/BerkanYildiz/litecoin/compare/0237e3dccfec808eeff0031dcd0f32ce9e8a2fa0...c5902a17df4fbdce7c8cd254cab7a1c28448098d) add the profile, the three-way recovery test and the expanded paper.

**[Earlier changes after the block study](https://github.com/BerkanYildiz/litecoin/compare/7f71853ad9dcd625e3831731fb643492205d768d...0237e3dccfec808eeff0031dcd0f32ce9e8a2fa0)** add an opt-in ML-DSA-44 PSBT finalizer, an external wallet harness, the Falcon recovery experiment and a SHRINCS test for lost signing state. The original v3/v4 spending rules and experimental charges are unchanged.

[Earlier Windows benchmarks and logs](https://raw.githubusercontent.com/BerkanYildiz/litecoin/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/benchmarks.zip) · [Linux supplement (PDF)](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/linux/litecoin-pq-linux-recovery.pdf) · [Four Linux benchmark archives and tables](https://github.com/BerkanYildiz/litecoin/tree/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/linux)

## What would these protections cost?

- **Falcon-512 + Schnorr** used 512 vB and took 82.7 µs to verify on this host. Standalone ML-DSA-44 used 1,030 vB and took 82.0 µs. Falcon key generation was much slower, which matters when a wallet generates fresh addresses.
- **SHRINCS** used 245 vB at depth 1 and 1,552 vB for stateless recovery. The compact path requires exclusive, durable signing state. The larger path lets a wallet with the original keys and parameters spend after losing that state.
- **SQIsign I** had the smallest standalone spend at 167 vB by weight. Verification took about 6.8 ms. The experimental verification budget raised its mempool size to 1,280 vB.

The wallet tests below compare Falcon and [ML-DSA-44 (FIPS 204)](https://csrc.nist.gov/pubs/fips/204/final), each with Schnorr. The [padded Falcon variant tested here](https://github.com/open-quantum-safe/liboqs/blob/0.17.0/docs/algorithms/sig/falcon.md) uses the submission format. The measurements do not establish equivalent security, production readiness or a preferred activation candidate.

## What changes

- **Witness v3** enables the [SHRINCS v0.2.0 verifier](https://github.com/BerkanYildiz/litecoin/blob/7283db4dab269ab308bf80ed93b43243e82b6adf/src/crypto/shrincs.cpp) with `-regtestshrincs=1`. A 32-byte commitment to the 48-byte public key supports both signing paths. The [reference specification](https://github.com/SHRINCS/shrincs-bip/blob/dca921a87d3829b432669bca73ca5086ef8f8b5f/SHRINCS.md) defines the scheme.
- **Witness v4** requires a build with `--enable-regtest-pq`, [liboqs 0.17.0](https://github.com/open-quantum-safe/liboqs/releases/tag/0.17.0) and `-regtestpq=1`. The [verifier](https://github.com/BerkanYildiz/litecoin/blob/7283db4dab269ab308bf80ed93b43243e82b6adf/src/script/regtest_pq.cpp) supports ML-DSA-44, Falcon-padded-512 and SQIsign-p324-3. A tagged 32-byte commitment binds the scheme, mode and required public keys. Hybrids require **both** signatures on the same message derived from that commitment and the default BIP 341 digest.
- **Witness v5** uses the same regtest flag as v4. The [group checker](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/src/script/interpreter.cpp) adds native grouped ML-DSA-44 and Falcon-padded-512 hybrids only. Earlier v4 nodes do not enforce v5.
- Both runtime flags default to off and require regtest. Use fresh data directories and matching peers. The original build fix adds the missing `<stdexcept>` include in `lockedpool.cpp`.
- The [external signer](https://github.com/BerkanYildiz/litecoin/blob/7f71853ad9dcd625e3831731fb643492205d768d/test/functional/feature_pq.py) uses disposable, in-memory keys. Production wallets, MWEB authorization and Scrypt mining are unchanged. The earlier [v3 wallet demo](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/README.md) covers transparent change and an MWEB peg-out.

[Original comparison commits](https://github.com/BerkanYildiz/litecoin/compare/3eb873b402764f5173d58eb0e17c397157379ebb...7283db4dab269ab308bf80ed93b43243e82b6adf) · [Spend records](https://github.com/BerkanYildiz/litecoin/blob/7283db4dab269ab308bf80ed93b43243e82b6adf/doc/shrincs/figures/pq-spends.csv) · [441 timing batches](https://github.com/BerkanYildiz/litecoin/blob/7283db4dab269ab308bf80ed93b43243e82b6adf/doc/shrincs/figures/pq-batches.csv) · [Ranges and medians](https://github.com/BerkanYildiz/litecoin/blob/7283db4dab269ab308bf80ed93b43243e82b6adf/doc/shrincs/figures/pq-summary.csv) · [Checksums](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/SHA256SUMS)

## Confirmed one-input, one-output spends

Each measured spend below has one 34-byte destination script. The [size model](https://github.com/BerkanYildiz/litecoin/blob/7283db4dab269ab308bf80ed93b43243e82b6adf/doc/shrincs/figures/model.csv) gives 111 vB for a Taproot key-path spend with the same shape. A hybrid adds 98 WU per input, or 24 vB after rounding in each of these examples.

| Mode | Bytes | WU | vB | Sigop units | Policy vB |
|---|---:|---:|---:|---:|---:|
| ML-DSA-44 | 3,836 | 4,118 | 1,030 | 32 | 1,030 |
| ML-DSA-44 + Schnorr | 3,934 | 4,216 | 1,054 | 33 | 1,054 |
| Falcon-512 | 1,667 | 1,949 | 488 | 32 | 488 |
| Falcon-512 + Schnorr | 1,765 | 2,047 | 512 | 33 | 512 |
| SQIsign I | 383 | 665 | 167 | 256 | 1,280 |
| SQIsign I + Schnorr | 481 | 763 | 191 | 257 | 1,285 |
| SHRINCS depth 1 | 697 | 979 | 245 | 32 | 245 |
| SHRINCS stateless | 5,926 | 6,208 | 1,552 | 32 | 1,552 |

The research budget assigns 32 units per ML-DSA or Falcon check and 256 for SQIsign, plus one for Schnorr. At the default 20 bytes per sigop, SQIsign occupies 167 vB by weight and is priced at 1,280 vB in the mempool. The block measurements below test this provisional choice. The original size comparison used a fixed fee of 20,000 litoshi per payment transaction. Policy vB reflects the chosen sigop floor and does not predict mainnet fees.

<details>
<summary>Two inputs, ten payments plus change, and the mixed transaction</summary>

| Mode | In | Out | Bytes | WU | vB | Sigop units | Policy vB |
|---|---:|---:|---:|---:|---:|---:|---:|
| ML-DSA-44 | 2 | 1 | 7,617 | 8,022 | 2,006 | 64 | 2,006 |
| ML-DSA-44 | 1 | 11 | 4,266 | 5,838 | 1,460 | 32 | 1,460 |
| ML-DSA-44 + Schnorr | 2 | 1 | 7,813 | 8,218 | 2,055 | 66 | 2,055 |
| ML-DSA-44 + Schnorr | 1 | 11 | 4,364 | 5,936 | 1,484 | 33 | 1,484 |
| Falcon-512 | 2 | 1 | 3,279 | 3,684 | 921 | 64 | 921 |
| Falcon-512 | 1 | 11 | 2,097 | 3,669 | 918 | 32 | 918 |
| Falcon-512 + Schnorr | 2 | 1 | 3,475 | 3,880 | 970 | 66 | 970 |
| Falcon-512 + Schnorr | 1 | 11 | 2,195 | 3,767 | 942 | 33 | 942 |
| SQIsign I | 2 | 1 | 711 | 1,116 | 279 | 512 | 2,560 |
| SQIsign I | 1 | 11 | 813 | 2,385 | 597 | 256 | 1,280 |
| SQIsign I + Schnorr | 2 | 1 | 907 | 1,312 | 328 | 514 | 2,570 |
| SQIsign I + Schnorr | 1 | 11 | 911 | 2,483 | 621 | 257 | 1,285 |
| Mixed | 6 | 1 | 11,791 | 12,688 | 3,172 | 643 | 3,215 |
| SHRINCS depth 1 | 2 | 1 | 1,339 | 1,744 | 436 | 64 | 436 |
| SHRINCS depth 1 | 1 | 11 | 1,127 | 2,699 | 675 | 32 | 675 |

The mixed payment combines all six v4 modes. For the ten-recipient batch, Falcon + Schnorr used 94.2 vB per recipient and ML-DSA + Schnorr used 148.4 vB per recipient, both including change. The separate v3 funding fixture used 271 bytes and 1,069 WU (268 vB).

</details>

## Native timings on one host

Each value is the median of 21 batch means in microseconds per operation, after one discarded warmup batch. Windows 11, Xeon E3-1245 v5, GCC 16.2.0, Core `-O1`, liboqs Release, one thread.

| Mode | Key generation (µs) | Signing (µs) | Verification (µs) |
|---|---:|---:|---:|
| ML-DSA-44 | 215.000 | 422.966 | 81.971 |
| ML-DSA-44 + Schnorr | 374.100 | 497.734 | 121.693 |
| Falcon-512 | 7,574.250 | 482.219 | 41.731 |
| Falcon-512 + Schnorr | 8,036.350 | 667.281 | 82.668 |
| SQIsign I | 17,292.400 | 48,392.500 | 6,763.200 |
| SQIsign I + Schnorr | 17,248.050 | 49,348.600 | 6,520.000 |
| SHRINCS depth 1 | — | — | 55.832 |
| SHRINCS depth 9 | — | — | 59.619 |
| SHRINCS stateless | — | — | 351.936 |

The [benchmark](https://github.com/BerkanYildiz/litecoin/blob/7283db4dab269ab308bf80ed93b43243e82b6adf/src/bench/pq.cpp) uses precomputed messages and repeated valid verification samples. Schnorr signing includes Core's self-check. SHRINCS has a native verifier and an external Python signer, so only its verification times are comparable. The SQIsign ranges overlap. The lower hybrid median is consistent with run-to-run variation. These timings exclude transaction hashing, block validation, storage and network propagation.

<details>
<summary>Charts comparing transaction weight, relay cost and verification time</summary>

![Weight-based and policy virtual sizes for eight spending modes](https://raw.githubusercontent.com/BerkanYildiz/litecoin/7283db4dab269ab308bf80ed93b43243e82b6adf/doc/shrincs/figures/pq-space.svg)

![Native median verification times and ranges for nine cases](https://raw.githubusercontent.com/BerkanYildiz/litecoin/7283db4dab269ab308bf80ed93b43243e82b6adf/doc/shrincs/figures/pq-times.svg)

</details>

## How many payments fit?

The [Windows block study](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/bench_blocks.py) measured **48 blocks containing 102,300 payments**.

Falcon + Schnorr fit **1,953 payments** per block and ML-DSA + Schnorr fit **948**. Both filled the weight budget. SQIsign used 79,872 of 80,000 sigop units at just 208,292 WU. A miner could still use the remaining weight for other payment types. With one script verification thread the median SQIsign block took 2.13 seconds to connect, about 21 times as long as a standalone ML-DSA block. This warrants more work on how to price verification.

<details>
<summary>Paired block measurements and methodology</summary>

| Workload | Payments | First limit | 1 thread (ms) | 4 threads (ms) |
|---|---:|---|---:|---:|
| Taproot | 9,007 | weight | 509.4 | 155.4 |
| Falcon-512 | 2,051 | weight | 121.9 | 38.3 |
| Falcon-512 + Schnorr | 1,953 | weight | 202.6 | 60.7 |
| Mixed | 1,497 | sigops | 1,882.5 | 644.3 |
| ML-DSA-44 | 971 | weight | 100.6 | 34.4 |
| ML-DSA-44 + Schnorr | 948 | weight | 135.7 | 37.1 |
| SQIsign I | 312 | sigops | 2,133.2 | 586.2 |
| SQIsign I + Schnorr | 311 | sigops | 2,212.3 | 695.6 |

![Block budget usage and median connection times](https://raw.githubusercontent.com/BerkanYildiz/litecoin/7f71853ad9dcd625e3831731fb643492205d768d/doc/shrincs/figures/pq-blocks.svg)

Each row summarizes six distinct blocks sent to two disconnected regtest nodes with empty mempools. They received identical bytes in alternating order. The mixed workload alternates Taproot with each of the six v4 modes in turn, stopping when the next spend would exceed either budget. It fit 749 Taproot and 748 v4 payments.

The medians use Core's block connection timer on the same Xeon host with one or four script verification threads. Each payment spends a distinct mature coinbase output and pays one 34-byte destination. The benchmark reuses one test key per mode per run. Constructing signatures, RPC transport, network propagation and the later cache flush are outside the timer. Results vary with host load and exclude MWEB. These are synthetic workloads, with no network TPS claim.

[Initial CSV](https://github.com/BerkanYildiz/litecoin/blob/7f71853ad9dcd625e3831731fb643492205d768d/doc/shrincs/figures/pq-blocks-initial.csv) · [Repeat CSV](https://github.com/BerkanYildiz/litecoin/blob/7f71853ad9dcd625e3831731fb643492205d768d/doc/shrincs/figures/pq-blocks.csv) · [Block logs](https://github.com/BerkanYildiz/litecoin/blob/aea26cf5f266d19e0aec02176b0f83e51db52795/doc/shrincs/logs/blocks.txt)

The first run overlapped other tests. The repeat ran without other regtest jobs. Both runs are included.

</details>

## Recovery and migration

A future rollout would need a consensus upgrade and wallet support for receiving, backing up and spending the new outputs. Users would then have to move existing coins under their original spending rules. A new output type cannot retroactively protect those coins. This RFC leaves activation, treatment of unmigrated coins and MWEB security to separate review.

A hybrid output also fixes the selected algorithms when the coin is received. If cryptanalysis weakens one of them, a wallet would still need both signatures to move funds to a replacement. Any migration plan must account for continued access to both signers.

For compact SHRINCS, the signer must reserve a fresh leaf and durably advance its counter **before signing**. A restore, rollback or second device can make that counter uncertain. In that case the signer should disable compact signing for the key, use the stateless path and rotate into a fresh output. A rescan cannot reconstruct signatures that never reached the chain. Recovery cannot undo prior leaf reuse.

None of the six v4 modes needs a one-time signing counter. A hybrid wallet must still recover both keys, the correct mode and address derivation. [NIST permits seed-based ML-DSA key regeneration](https://csrc.nist.gov/Projects/Post-Quantum-Cryptography/faqs). Wallets still need common derivation and discovery rules. The original six-mode test uses ephemeral keys.

**Earlier two-build restore test.** A separate [test signer](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/restore.py) restored both hybrids from a disposable 32-byte backup. It generated the same 12 receive and change scripts with two builds of liboqs 0.17.0, including one built without Falcon AVX2. A wrong backup found no outputs and refused the mismatched input.

- The original process signed and discarded a payment per scheme before relaying another. A second process recovered the four funded outputs while the first stayed active.
- The node with `-mempoolreplacement=1` accepted the new higher-fee spends. The default node rejected both mempool replacements and accepted the mined block containing them.
- After both processes exited, a cold restore found the change and a second payment beyond an unused address index. Both nodes agreed on the resulting balances. [Recovery log](https://github.com/BerkanYildiz/litecoin/blob/aea26cf5f266d19e0aec02176b0f83e51db52795/doc/shrincs/logs/restore.txt)

The test uses the same software, a fixed scan window, ephemeral keys and a test-only derivation convention. A process-wide liboqs randomness callback runs only during key generation inside an isolated signer and is removed before signing. Independent wallet compatibility, persistent storage, hardware signing and production key derivation remain open.

A possible wallet flow after a future consensus upgrade would offer fresh addresses, automatic change and an explicit migration showing the fee and privacy impact. Existing outputs would still need to move under their original rules. A transparent MWEB withdrawal changes privacy and leaves [MWEB ownership and value conservation](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/doc/shrincs/README.md#migration-across-the-mweb-boundary) as separate work.

### What other projects teach us about migration

[Sections 18 and 19 of the paper](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/doc/shrincs/README.md#how-five-projects-handle-migration) compare five published designs. The measurements in this PR are from Litecoin regtest.

- **Changing the spending rule.** [Algorand](https://dev.algorand.co/concepts/accounts/post-quantum/) can rekey an account to Falcon-1024. [TRON on Nile](https://github.com/tronprotocol/tips/issues/899) can change signing permissions, and [Sui](https://www.docs.sui.io/develop/transactions/transaction-auth/post-quantum-signatures) supports ML-DSA-65 aliases. A new key helps only if the previous key can no longer spend by itself. Each existing Litecoin output keeps its original rule until spent. A migration tool should report funds left under that rule after confirmation.
- **Restoring funds.** [Tidecoin's PQHD design](https://github.com/tidecoin/tidecoin/blob/aa8248c386e4bbc82fc7012d60d6f7b0927cffbf/doc/design/pqhd.md) distinguishes generating Falcon keys from finding old payments. Our 8,192-key comparison used known paths. The new test covers skipped indices, repeated payments and change. Recovering historical wallet settings after switching providers remains open.
- **Recovering signing state.** [Quip's client](https://github.com/QuipNetwork/ethereum-sdk/blob/e33e2b1b002a5a24ca1ebb14d21b15db6591cd1e/src/v1/shrincs/leafReservation.ts) reserves one-time keys locally, and its [smart account](https://github.com/QuipNetwork/ethereum-sdk/blob/e33e2b1b002a5a24ca1ebb14d21b15db6591cd1e/INVARIANTS.md) tracks confirmed use and revocation. A rescan cannot account for unpublished signatures. The Litecoin test selected the stateless fallback explicitly. Automatic handling across restarts remains open.
- **Signing state.** [QRL's XMSS wallet](https://github.com/theQRL/qrl-wallet/pull/589) merged a fix to reserve one-time indices across windows. This reinforces the case for stateless signing when a restored wallet cannot account for earlier signatures.
- **Support beyond the verifier.** NEAR supports [ML-DSA-65 access keys](https://docs.near.org/protocol/accounts-contracts/access-keys). A [forknet traffic tool](https://github.com/near/nearcore/issues/16222) stopped when it encountered them. [Stellar Protocol 30](https://stellar.org/quantum-readiness) supports ML-DSA in contracts, with classic signers planned separately. Wallet, indexer and test infrastructure need their own migration checks.
- **Multiple inputs.** [CKB's SPHINCS+ lock](https://docs.nervos.org/docs/ckb-features/native-quantum-resistance) can share a witness for inputs with identical lock scripts. Our v4 rules verify each input separately. The separate v5 experiment limits sharing to contiguous runs and binds the previous scripts and their order.

### Restoring from a backup

The [earlier Go harness](https://github.com/BerkanYildiz/litecoin/tree/a3ff0fbbbf856105a39ccc9f4f934e7834517da9/contrib/ltc-shrincs/interop) matched the Schnorr keys on all 12 paths and recovered and spent all six ML-DSA-44 hybrid outputs. The 8,192-key comparison retains the original six Falcon paths under backup zero. The PQDESC tests below use a separate derivation profile.

### ML-DSA-44 with PSBT v0 and v2

The [external signer](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/pqdesc/wallet.py) derives receive and change keys, checks an approved payment plan and signs with or without Schnorr. The [native finalizer](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/src/psbt.cpp) assembles the v4 witness and verifies it before consuming the partial fields. Python and Litecoin Core extracted byte-identical payments from the signed PSBTs. A third node without `-regtestpq` declined finalization.

| Confirmed payment | ML-DSA-44 | ML-DSA-44 + Schnorr |
|---|---:|---:|
| One input, payment and change | 1,073 vB (v0) | 1,097 vB (v0) |
| Two inputs, payment and change | 2,049 vB (v2) | 2,098 vB (v2) |
| Two change inputs, one output | 2,006 vB (v2) | 2,055 vB (v0) |

Both nodes confirmed the six spends in each of two runs, including a restore with a portable liboqs build. [The test](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/pqdesc/regtest.py) covers a skipped index, repeated payments, cold change recovery, the wrong backup, modified amounts and signatures, and a missing Schnorr co-signature. The signer assumes a known profile, a fixed scan window and a trusted payment plan.

The [offline checker](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/recovery/pqdesc/README.md) reproduced four [PQDESC creator vectors](https://github.com/quantova-inc/pq-sign-vectors/blob/47918733a71cb0a56225e7d1bfb235fd9c45314e/bitcoin-pqdesc/vectors.json) at [bitcoin/bips#2409](https://github.com/bitcoin/bips/pull/2409). The two [additional change examples](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/recovery/pqdesc/change.json) at `360h/1h/0h` produced `#cgv40rzx` for ML-DSA-44 and `#s9me7k5v` for SLH-DSA-SHA2-128s. liboqs also reproduced the ML-DSA change key. The six offline signature checks used a stand-in message. Litecoin uses its own v4 digest, commitment and proprietary Schnorr fields. SLH-DSA was tested only offline.

### SHRINCS after an unpublished signature

A [first signer](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/pqdesc/shrincs_recovery.py) created a 548-byte compact signature at counter zero and exited without broadcasting. A scan still found the original output. A clean process restored the key and tree parameters, increased the fee by 10,000 litoshis and signed using `state_ctr=None`. Both nodes confirmed the 1,552 vB payment with a 5,777-byte signature. Both signatures verified under the same key. The harness explicitly selected the stateless path. A wallet would need to preserve that decision across rescans and restarts.

## Validation and reproduction

**Earlier Windows tests.** [117 selected native cases and the recovery logs](https://github.com/BerkanYildiz/litecoin/blob/ff4feb03ebba7d2d93a1c6ed8f8e8c5b6bac2aaa/doc/shrincs/recovery/results.txt) cover PSBT, script, transaction and SHRINCS checks on a walletless build. The existing v3, v4 and hybrid recovery tests passed. The 19-spend table matched the previous measurements. The earlier Linux results below predate these PSBT changes.

[Linux CI](https://github.com/BerkanYildiz/litecoin/actions/runs/48985704375) and [the repeat with independent signers](https://github.com/BerkanYildiz/litecoin/actions/runs/48987276897) ran on the fork with the same node code as `7f71853`. Each of the four jobs passed 1,184 native tests and reproduced all 19 size and policy rows. The [Linux results](https://github.com/BerkanYildiz/litecoin/tree/8994a85166d5a5ffd466be43476da186b54171ff/doc/shrincs/linux) include 1,764 timing batches and 32 blocks with 68,200 payments.

| Median verification time, µs | AMD EPYC 9V74 | Arm N2, first | Intel Xeon 8573C | Arm N2, repeat |
|---|---:|---:|---:|---:|
| ML-DSA-44 + Schnorr | 55.8 | 76.7 | 55.5 | 77.0 |
| Padded Falcon-512 + Schnorr | 73.7 | 63.5 | 78.3 | 64.4 |

Each cell is the median of 21 batch means on a four-vCPU Ubuntu 24.04 VM. The ordering changed by host. Each block workload ran once per job. Low-power hardware and initial synchronization remain unmeasured.

The [19-spend regression run](https://github.com/BerkanYildiz/litecoin/blob/aea26cf5f266d19e0aec02176b0f83e51db52795/doc/shrincs/logs/pq-rerun.txt) reproduced the original CSV byte for byte after the test helper changed. The following native and functional test counts refer to the original comparison revision.

- Built [the comparison revision](https://github.com/BerkanYildiz/litecoin/commit/7283db4dab269ab308bf80ed93b43243e82b6adf) locally with and without the v4 dependency. Mainnet, testnet and signet rejected `-regtestpq`. The control build rejected it on regtest and still passed the v3 test.
- Passed 60 selected native cases and six functional tests on the walletless build. The tests cover the two signature experiments, CLTV, NULLDUMMY, CSV activation and SegWit P2P behavior.
- Confirmed 19 v4 spends. A second node verified the mined block with an empty mempool. The mining node disconnected and reconsidered the block. Tests also rejected modified signatures, keys, lengths, modes, outputs and input ordering.
- Reconfirmed four SHRINCS cases and reproduced every original public signing vector. The [local logs](https://github.com/BerkanYildiz/litecoin/tree/aea26cf5f266d19e0aec02176b0f83e51db52795/doc/shrincs/logs) include the control build and the startup checks.

Follow the [build guide](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/contrib/ltc-shrincs/comparison.md) first. Set `LTC_REGTEST_OQS_LIB` to the matching shared library or the v4 test skips. The figure generator reads the checked-in data. Use a fresh destination for each block run. The build guide includes the second library configuration and the optional `--restore-lib` argument.

```sh
src/test/test_litecoin --run_test=shrincs_tests
python3 test/functional/feature_shrincs.py
python3 test/functional/feature_pq.py --pq-results=spends.csv
src/bench/bench_pq > batches.csv
python3 contrib/ltc-shrincs/restore.py
python3 contrib/ltc-shrincs/discovery.py --report=discovery.json
python3 contrib/ltc-shrincs/groups.py --report=groups.csv
python3 contrib/ltc-shrincs/migration_test.py --report=wallet.json
python3 contrib/ltc-shrincs/pqdesc/regtest.py --configfile=test/config.ini
python3 contrib/ltc-shrincs/bench_blocks.py --results=blocks.csv
python3 doc/shrincs/generate_figures.py
```

For the 8,192-key comparison, use the [two runs in the profile guide](https://github.com/BerkanYildiz/litecoin/blob/2645cca9e7d77506864e2cd6d4ac793ef4b88029/contrib/ltc-shrincs/pqdesc/profile/README.md#6-reproduction). For the six-path .NET 10 Falcon test, the pinned SHRINCS reference and a portable liboqs build, follow the [recovery guide](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/contrib/ltc-shrincs/pqdesc/README.md). The separate [Go tests](https://github.com/BerkanYildiz/litecoin/tree/a3ff0fbbbf856105a39ccc9f4f934e7834517da9/contrib/ltc-shrincs/interop) reconstruct the digest and check ML-DSA-44 and padded Falcon-512 with and without Schnorr. Both Linux hosts replayed 14 Windows-generated spends and produced fresh sets that also confirmed on Windows. The independent check covers one input and one output. SQIsign and SHRINCS remain outside it.

<details>
<summary>Earlier SHRINCS-only CI and timings on separate hosts</summary>

The [earlier Linux run](https://github.com/BerkanYildiz/litecoin/actions/runs/48901756230) covered the [original v3 revision](https://github.com/BerkanYildiz/litecoin/commit/3eb873b402764f5173d58eb0e17c397157379ebb) with a CI-only workflow. It passed 1,183 native cases and seven selected functional tests with SQLite descriptor wallets. Those results predate the six v4 modes. The Windows comparison above used a walletless build.

| Path | Signature | Linux ns/op | Linux op/s | Linux err% | Windows median µs | Windows range µs |
|---|---:|---:|---:|---:|---:|---:|
| Stateful, depth 1 | 548 B | 14,937.21 | 66,946.92 | 0.6% | 108.537 | 107.047–125.091 |
| Stateful, depth 9 | 677 B | 15,357.70 | 65,113.93 | 0.5% | 112.582 | 110.387–135.106 |
| Stateless | 5,777 B | 92,996.64 | 10,753.08 | 0.9% | 676.762 | 666.474–723.939 |

[Linux benchmark log](https://github.com/BerkanYildiz/litecoin/actions/runs/48901756230/job/150394300530#step:13:1) · Ubuntu 24.04, Clang `-O1 -g0`, `bench_litecoin`. Each case reported 0.01 s. The runner warned about CPU frequency variability with turbo enabled.

[All 63 Windows batch means](https://github.com/BerkanYildiz/litecoin/blob/3eb873b402764f5173d58eb0e17c397157379ebb/doc/shrincs/figures/verification.csv) · Windows 11, Xeon E3-1245 v5, MSVC 19.52 `/O2`, standard SHA-256. After 100 warmups per vector, one thread ran 21 batches of 250 checks. Windows statistics summarize the batch means.

The hosts and sampling methods differ. Both runs time only signature verification.

<details>
<summary>Earlier Linux benchmark runs during development</summary>

| Run | Signature | ns/op | op/s | err% |
|---|---:|---:|---:|---:|
| [48898959728](https://github.com/BerkanYildiz/litecoin/actions/runs/48898959728) | 548 B | 14,859.09 | 67,298.86 | 0.5% |
| | 677 B | 15,326.31 | 65,247.28 | 0.4% |
| | 5,777 B | 92,243.50 | 10,840.87 | 0.5% |
| [48901418171](https://github.com/BerkanYildiz/litecoin/actions/runs/48901418171) | 548 B | 16,717.65 | 59,817.01 | 1.3% |
| | 677 B | 17,404.29 | 57,457.10 | 2.0% |
| | 5,777 B | 92,019.36 | 10,867.28 | 0.5% |

Each case reported 0.01 s. Both runs finished the benchmarks but failed functional test setup. The subsequent successful v3 run corrected the synthetic block version and supplied the first MWEB peg-in.

</details>

</details>

## Core PSBT finalization across v4 suites

The regtest-only `finalizepsbt` path now accepts signed PSBT v0 and v2 packets for ML-DSA-44, padded Falcon-512 and SQIsign Level I, alone or with a Schnorr co-signature. It builds each v4 witness and verifies the entire spend before extraction. ML-DSA-44 uses the pinned draft PQDESC fields. Suite IDs `02` and `03` for Falcon and SQIsign are Litecoin regtest extensions, not an adopted Bitcoin PSBT standard.

| Suite | PQ only | With Schnorr |
|---|---:|---:|
| ML-DSA-44 | 1,030 vB | 1,054 vB |
| Padded Falcon-512 | 488 vB | 512 vB |
| SQIsign Level I | 167 vB | 191 vB |

These are weight-based sizes for one input and one output. The new [functional test](https://github.com/BerkanYildiz/litecoin/blob/c9879689262cf39b0a66160851abc2d8e4d547c2/contrib/ltc-shrincs/pqdesc/core_finalizer.py) finalized 12 packets (both PSBT versions × six modes). Core extracted the same raw transaction as the independent signer in each case. Two enabled nodes confirmed the six distinct payments, and a node without `-regtestpq` declined finalization. Changed, missing, short and ambiguous fields failed finalization. The prior [ML-DSA wallet recovery test](https://github.com/BerkanYildiz/litecoin/blob/c9879689262cf39b0a66160851abc2d8e4d547c2/contrib/ltc-shrincs/pqdesc/regtest.py) also passed unchanged.

Run the new test with `LTC_REGTEST_OQS_LIB` set to the pinned liboqs 0.17.0 build: `python3 contrib/ltc-shrincs/pqdesc/core_finalizer.py --configfile=test/config.ini`. This finalizer test uses an external signer. A watch-only wallet prepares unsigned v4 migrations from imported public scripts. The separate native path handles both signing keys for the ML-DSA-44 and padded Falcon-512 hybrids. This path does not finalize v5 grouped proofs or MWEB inputs.

The [updated research whitepaper](https://github.com/BerkanYildiz/litecoin/blob/6a1012ed710f76a69729730cd55a1d953579c90b/doc/shrincs/litecoin-shrincs.pdf) records the result on page 35 (PDF page number; printed page 34). The [Markdown source](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/doc/shrincs/README.md#from-backup-to-a-signed-payment) and [PSBT field guide](https://github.com/BerkanYildiz/litecoin/blob/a7266ab84325102523599fac5b42d265fd5b45ab/contrib/ltc-shrincs/pqdesc/README.md#core-finalization-for-all-three-v4-suites) remain editable.

## Questions for review

- If quantum progress or AI-assisted cryptanalysis shortens the migration window, which outputs should wallets help users move first?
- What would wallets and hardware signers need to migrate a hybrid output if one signature scheme loses trust while the other remains secure?
- How should block validation and relay price each verification on slower nodes? Which mixed-block workloads would you use to calibrate the current 32 and 256 unit charges?
- Which additional vectors and arithmetic tests should a wallet pass before supporting the Falcon recovery profile?
- What should a signer persist after an uncertain SHRINCS restore, and how should a PSBT coordinator recognize the resulting fee change?

### Follow-up experiments

- [x] Generate both hybrid key pairs in encrypted Core wallets, review and approve in Qt, restore a backup and spend again.
- [ ] Review the native record format, exercise interrupted writes and test recovery without a new full backup for each address.
- [x] Recover v4 hybrids in a Core watch-only wallet and confirm both migrations after reviewing the fees.
- [x] Finalize signed PSBT v0/v2 packets for all three v4 suites, with and without Schnorr.

- [x] Rehearse a Taproot transfer to both hybrids, restore a sparse wallet, rotate to the other scheme and recover a late Taproot deposit.
- [x] Compare grouped and individual hybrid proofs with identical, distinct and reordered scripts.
- [x] Quote and approve an automatic migration. Interrupt relay, reorganize the chain, restore from the initial fixture and rotate both hybrid algorithms.
- [x] Measure Falcon public-key reconstruction for independent keys, including singular fallbacks and paired block connection times.
- [ ] Review v5 validation costs on mixed blocks and test migration with pruned history, independent hardware signers and power loss during journal writes.
- [x] Compare full and mixed blocks on one host with two script verification settings.
- [x] Restore both hybrid schemes in a second process and test opt-in fee replacement and change recovery.
- [ ] Repeat on lower-power hardware with varied keys and transaction shapes, including synchronization costs.
- [x] Cross-check single-input ML-DSA and padded Falcon spends, with and without Schnorr, against Go implementations.
- [ ] Extend independent checks to other transaction shapes, SQIsign and SHRINCS.
- [x] Reproduce the original Falcon + Schnorr outputs with Bouncy Castle and verify all six confirmed spends in Go.
- [x] Restore ML-DSA-44 from backup and compare PSBT v0/v2 finalization in Python and Core.
- [x] Exercise SHRINCS stateless recovery after an unbroadcast compact signature.
- [x] Define deterministic Falcon recovery and test 8,192 keys with three signers on Windows x64.
- [ ] Repeat Falcon recovery with new backups on other architectures and in independent wallets and hardware signers.
- [ ] Repeat the PSBT tests on Linux.
- [ ] Exercise v4 inputs together with MWEB transactions and document the authorization boundary.
