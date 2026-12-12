#!/usr/bin/env python3
# Copyright (c) 2026 The Litecoin Core developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Cross-check eight v4 spends and six recovered outputs using public regtest fixtures."""

from base64 import b64decode, b64encode
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[2] / "test" / "functional"))
from restore import SUITES, VECTORS, derive, load_library  # noqa: E402
from feature_pq import HYBRID, VERSION, Signer, payment  # noqa: E402
from test_framework.address import ADDRESS_BCRT1_P2WSH_OP_TRUE  # noqa: E402
from test_framework.blocktools import COINBASE_MATURITY, create_block, create_coinbase  # noqa: E402
from test_framework.messages import COIN, CTxOut  # noqa: E402
from test_framework.script import SIGHASH_DEFAULT, TaggedHash, TaprootSignatureHash  # noqa: E402
from test_framework.script_util import program_to_witness_script  # noqa: E402
from test_framework.test_framework import BitcoinTestFramework  # noqa: E402
from test_framework.util import assert_equal  # noqa: E402


class SignedWitness:
    """Supply an existing witness to the payment builder."""

    def __init__(self, vector):
        self.stack = [b64decode(item, validate=True) for item in vector["witness"]]

    def witness(self, tx, spent, index):
        return self.stack


def public_vector(source, tx, prevout, program):
    """Recompute the digest from the Python transaction and the actual spent output."""
    stack = tx.wit.vtxinwit[0].scriptWitness.stack
    prev = tx.vin[0].prevout
    assert_equal(TaggedHash("Litecoin/Regtest/PQ/Key", b"".join(stack[1::2])), program)
    sighash = TaprootSignatureHash(tx, [prevout], SIGHASH_DEFAULT)
    return {
        "source": source, "funding_txid": f"{prev.hash:064x}", "vout": prev.n,
        "program": program.hex(),
        "digest": TaggedHash("Litecoin/Regtest/PQ/Spend", program + sighash).hex(),
        "witness": [b64encode(item).decode("ascii") for item in stack],
    }


class InteropTest(BitcoinTestFramework):
    def set_test_params(self):
        self.num_nodes = 2
        self.setup_clean_chain = True
        self.extra_args = [["-regtestpq=1", "-acceptnonstdtxn=0", f"-par={i}"] for i in (1, 2)]

    def add_options(self, parser):
        parser.add_argument("--interop", type=Path, required=True, help="Go test executable")
        parser.add_argument("--oqs-lib", default=os.environ.get("LTC_REGTEST_OQS_LIB"))
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--output", type=Path, help="Write fresh public vectors to a new directory")
        mode.add_argument("--replay", action="store_true", help="Mine the checked-in public vectors")

    def compare_paths(self, library, programs):
        """Compare receive and change commitments for the public restore.py backup."""
        results = {}
        for scheme in SUITES:
            suite, name = scheme[:2]
            matches = 0
            for branch in range(2):
                for index in range(3):
                    path = f"{suite | HYBRID:02x}/{branch}/{index}"
                    signer = derive(library, bytes(range(32)), scheme, branch, index)
                    ours = signer.program.hex()
                    other = programs[path]["program"]
                    assert_equal(programs[path]["xonly"], signer.xonly.hex())
                    if branch == index == 0:
                        assert_equal(ours, VECTORS[suite])
                    matches += ours == other
                    results[path] = {"go": other, "liboqs": ours, "xonly": signer.xonly.hex()}
            self.log.info("%s + Schnorr matched %d/6 hybrid commitments", name, matches)
            assert_equal(matches, 6 if suite == 1 else 0)
        return results

    def fund(self, keys):
        """Create and mature the same coinbase layout on each host."""
        node = self.nodes[0]
        funding = create_coinbase(1)
        funding.vout = [CTxOut(3 * COIN, program_to_witness_script(VERSION, key)) for key in keys]
        funding.rehash()
        first = create_block(int(node.getbestblockhash(), 16), funding, version=0x20000000)
        first.solve()
        assert_equal(node.submitblock(first.serialize().hex()), None)
        self.generatetoaddress(node, COINBASE_MATURITY, ADDRESS_BCRT1_P2WSH_OP_TRUE)
        return funding

    def fresh(self, tool):
        if not self.options.oqs_lib:
            raise RuntimeError("Set LTC_REGTEST_OQS_LIB to the shared liboqs 0.17.0 library")
        library = load_library(self.options.oqs_lib)
        programs = json.loads(subprocess.check_output([tool, "programs"]))
        paths = self.compare_paths(library, programs)
        assert_equal(paths, json.loads((HERE / "testdata/recovery.json").read_bytes()))
        local = [Signer(library, scheme, hybrid) for scheme in SUITES for hybrid in (False, True)]
        keys = [bytes.fromhex(programs[f"{s.key[0]:02x}/0/0"]["program"]) for s in local]
        keys.extend(s.program for s in local)
        # Fund all six ML-DSA hybrid addresses from liboqs. Go gets only the funding txid.
        keys.extend(bytes.fromhex(paths[f"81/{b}/{i}"]["liboqs"]) for b in range(2) for i in range(3))
        funding = self.fund(keys)
        external = json.loads(subprocess.check_output([tool, "sign", funding.hash]))
        restored = json.loads(subprocess.check_output([tool, "restore", funding.hash]))
        assert_equal(len(external), len(local))
        assert_equal(len(restored), 6)
        signers = [SignedWitness(v) for v in external] + local + [SignedWitness(v) for v in restored]
        txs = [payment(funding, [i], [signer], 1) for i, signer in enumerate(signers)]
        library.OQS_destroy()
        sources = ["go"] * 4 + ["liboqs"] * 4 + ["restored"] * 6
        vectors = [public_vector(sources[i], tx, funding.vout[i], keys[i])
                   for i, tx in enumerate(txs)]
        assert_equal(vectors[:4], external)
        assert_equal(vectors[8:], restored)
        return txs, vectors

    def replay(self):
        vectors = json.loads((HERE / "testdata/vectors.json").read_bytes())
        keys = [bytes.fromhex(v["program"]) for v in vectors]
        funding = self.fund(keys)
        txs = [payment(funding, [i], [SignedWitness(v)], 1) for i, v in enumerate(vectors)]
        for i, v in enumerate(vectors):
            assert_equal(public_vector(v["source"], txs[i], funding.vout[i], keys[i]), v)
        return txs, vectors

    def run_test(self):
        node, peer = self.nodes
        tool = str(self.options.interop.resolve())
        txs, vectors = self.replay() if self.options.replay else self.fresh(tool)
        payload = json.dumps(vectors, indent=2) + "\n"
        subprocess.run([tool, "verify"], input=payload, text=True, check=True)
        self.log.info("Go verified both sets of signatures and all 14 transaction digests")

        # Keep the second node off the relay path so it first sees the spends in a block.
        peer.setnetworkactive(False)
        for i, tx in enumerate(txs):
            raw = tx.serialize().hex()
            result = node.testmempoolaccept([raw])[0]
            assert result["allowed"], result
            assert_equal(node.sendrawtransaction(raw), tx.hash)
            mode = i % 4 if i < 8 else 1
            assert_equal(result["vsize"], tx.get_vsize(), (1030, 1054, 488, 512)[mode])
            scheme = SUITES[mode // 2][1] + ("+Schnorr" if mode % 2 else "")
            self.log.info("%s %s %d vB accepted", vectors[i]["source"], scheme, tx.get_vsize())
        tip = self.generatetoaddress(node, 1, ADDRESS_BCRT1_P2WSH_OP_TRUE, sync_fun=self.no_op)[0]
        assert_equal(peer.getrawmempool(), [])
        assert_equal(peer.submitblock(node.getblock(tip, 0)), None)
        assert_equal(peer.getbestblockhash(), tip)
        for tx in txs:
            for n in self.nodes:
                assert_equal(n.gettxout(tx.hash, 0, False)["confirmations"], 1)
        self.log.info("Eight comparison and six restored spends confirmed on both nodes")
        if self.options.output:
            self.options.output.mkdir(parents=True, exist_ok=False)
            (self.options.output / "vectors.json").write_bytes(payload.encode("ascii"))


if __name__ == "__main__":
    InteropTest().main()
