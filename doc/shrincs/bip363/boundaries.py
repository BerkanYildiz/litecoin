#!/usr/bin/env python3
"""Check the draft BIP 363 encoding change with disposable regtest spends."""

from pathlib import Path
import secrets
import sys

sys.path.insert(0, str(Path.cwd() / "contrib" / "ltc-shrincs" / "pqdesc"))
from regtest_utils import confirm, fund
from recovery_test import unsigned
from generate import reference
from feature_shrincs import key_hash, message
from test_framework.key import compute_xonly_pubkey
from test_framework.messages import COIN
from test_framework.script_util import program_to_witness_script
from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import assert_equal


class Boundaries(BitcoinTestFramework):
    def set_test_params(self):
        self.num_nodes = 2
        self.setup_clean_chain = True
        self.wallet_names = []
        self.extra_args = [["-regtestshrincs=1", "-acceptnonstdtxn=0"] for _ in range(2)]

    def add_options(self, parser):
        parser.add_argument("--reference", type=Path, required=True)

    def run_test(self):
        ref = reference(self.options.reference)
        depths = [32, 33, 64, 65, 255]
        pairs = [ref.shrincs_keygen(secrets.token_bytes(48), bytes([ref.FXMSS_SHAPE_UNBALANCED, depth]))
                 for depth in depths]
        funding = fund(self, [program_to_witness_script(3, key_hash(pk)) for _, pk in pairs], COIN)
        accepted = []
        for i, (depth, (secret, pk)) in enumerate(zip(depths, pairs)):
            target = program_to_witness_script(1, compute_xonly_pubkey((i + 1).to_bytes(32, "big"))[0])
            tx = unsigned(funding, i, target, 30000)
            digest = message(tx, [funding.vout[i]], 0)
            sig = ref.shrincs_sign(digest, b"", secret, depth - 1, None)
            assert_equal(255 - sig[0], depth)
            assert ref.shrincs_verify(digest, sig, b"", pk)
            pad = min(8, (depth + 7) // 8) - 4
            if pad:
                old = sig[:17] + bytes(pad) + sig[17:]
                assert not ref.shrincs_verify(digest, old, b"", pk)
                tx.wit.vtxinwit[0].scriptWitness.stack = [old, pk]
                verdict = self.nodes[0].testmempoolaccept([tx.serialize().hex()])[0]
                assert not verdict["allowed"] and "script-verify-flag" in verdict["reject-reason"], verdict
            tx.wit.vtxinwit[0].scriptWitness.stack = [sig, pk]
            self.log.info("depth=%d signature=%d vB=%d obsolete_padding_rejected=%d", depth, len(sig), tx.get_vsize(), pad)
            accepted.append(tx)
        confirm(self, accepted)


if __name__ == "__main__":
    Boundaries().main()
