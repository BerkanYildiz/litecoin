#!/usr/bin/env python3
# Copyright (c) 2026 The Litecoin Core developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""Regenerate Linux summaries directly from the archived GitHub Actions ZIPs."""

from collections import defaultdict
import csv
from hashlib import sha256
from pathlib import Path
from statistics import median
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def rows(archive, name):
    return list(csv.DictReader(archive.read(name).decode("ascii").splitlines()))


def summarize(archive):
    """Report batch means in microseconds per operation."""
    groups = defaultdict(list)
    for row in rows(archive, "batches.csv"):
        key = (row["scheme"], row["operation"])
        count = int(row["iterations"])
        assert count > 0 and int(row["elapsed_ns"]) > 0
        assert int(row["batch"]) == len(groups[key]) + 1
        groups[key].append((count, int(row["elapsed_ns"]) / (1000 * count)))
    assert len(groups) == 21
    for (scheme, op), batches in groups.items():
        counts, timings = zip(*batches)
        assert len(batches) == 21 and len(set(counts)) == 1
        stats = min(timings), median(timings), max(timings)
        yield [scheme, op, len(batches), counts[0], *(f"{v:.3f}" for v in stats)]


def write_csv(name, header, data):
    with (ROOT / name).open("w", newline="", encoding="ascii") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(data)


def main():
    timings, blocks = [], []
    expected = (ROOT / "spends.csv").read_bytes().replace(b"\r\n", b"\n")
    with (ROOT / "archives.csv").open(encoding="ascii") as stream:
        manifest = list(csv.DictReader(stream))
    for entry in manifest:
        run, arch = entry["run"], entry["arch"]
        path = ROOT / run / f"pq-{arch}.zip"
        assert sha256(path.read_bytes()).hexdigest() == entry["sha256"]
        with ZipFile(path) as archive:
            assert archive.read("workflow-commit.txt").decode().strip() == entry["commit"]
            assert archive.read("cpu.txt").decode().splitlines()[0] == arch
            assert archive.read("spends.csv") == expected and len(rows(archive, "spends.csv")) == 19
            for name in ("pq", "shrincs", "restore", "blocks"):
                assert b"Tests successful" in archive.read(name + ".txt")
            timings.extend([run, arch, *values] for values in summarize(archive))
            samples = rows(archive, "blocks.csv")
            assert len(samples) == len({row["scheme"] for row in samples}) == 8
            assert sum(int(row["payments"]) for row in samples) == 17050
            for row in samples:
                assert int(row["weight_WU"]) <= 4_000_000 and int(row["sigops"]) <= 80_000
                assert float(row["par1_ms"]) > 0 and float(row["par4_ms"]) > 0
                blocks.append([run, arch, *row.values()])
    assert timings and len({row[-1] for row in blocks}) == len(blocks)
    write_csv("timings.csv", ["run", "arch", "scheme", "operation", "batches", "iterations",
                             "min_us", "median_us", "max_us"], timings)
    write_csv("blocks.csv", ["run", "arch", *samples[0].keys()], blocks)
    print(f"Checked {len(manifest)} archives, {len(timings) * 21} batches and {len(blocks)} blocks")


if __name__ == "__main__":
    main()
