#!/usr/bin/env python3
# Copyright (c) 2026 The Litecoin Core developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Check three measured runs and emit the paired v4 and v5 figure data."""

import csv
import json
from pathlib import Path
from statistics import median
import sys


def summarize(rows, version):
    """Check all sizes and take the median over nine signer measurements."""
    row = rows[0]
    assert all(list(item.values())[:10] == list(row.values())[:10] for item in rows)
    assert int(row["version"]) == version
    n = int(row["inputs"])
    proofs = n if version == 4 else {"same": 1, "two runs": 2, "distinct": n, "alternating": n}[row["shape"]]
    extra = {"ML-DSA-44": 3837, "Falcon-padded-512": 1668}[row["scheme"]]
    weight = 214 + 165 * n + proofs * extra
    assert int(row["weight"]) == weight
    assert int(row["bytes"]) == weight - 3 * (53 + 41 * n)
    assert int(row["vsize"]) == int(row["policy_vsize"]) == (weight + 3) // 4
    assert int(row["proofs"]) == proofs
    assert int(row["sigops"]) == 32 * proofs + n
    elapsed = median(int(item[f"sign{i}_us"]) for item in rows for i in range(1, 4))
    return row["vsize"], row["sigops"], elapsed


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    folder = Path(__file__).resolve().parent
    runs = []
    for i in range(1, 4):
        with (folder / f"groups{i}.csv").open(encoding="ascii") as stream:
            runs.append(list(csv.DictReader(stream)))
        assert len(runs[-1]) == 36
        report = json.loads((folder / f"wallet{i}.json").read_bytes())
        assert [s["fee"] for s in report["sweeps"]] == [7752, 2224, 1024, 2108]
        assert all(s["fee"] == 2 * s["vsize"] == 2 * s["policy_vsize"] for s in report["sweeps"])
    assert len({row["txid"] for run in runs for row in run}) == 108
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("scheme", "shape", "inputs", "v5_proofs", "v4_vB", "v5_vB", "v4_sigops", "v5_sigops",
                     "v4_sign_us", "v5_sign_us"))
    for i in range(0, 36, 2):
        v4 = summarize([run[i] for run in runs], 4)
        v5 = summarize([run[i + 1] for run in runs], 5)
        before, after = runs[0][i:i + 2]
        assert all(before[k] == after[k] for k in ("scheme", "shape", "inputs"))
        writer.writerow((after["scheme"], after["shape"], after["inputs"], after["proofs"],
                         v4[0], v5[0], v4[1], v5[1], v4[2], v5[2]))
