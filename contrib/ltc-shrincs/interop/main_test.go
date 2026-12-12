// Copyright (c) 2026 The Litecoin Core developers
// Distributed under the MIT software license, see the accompanying file COPYING.

package main

import (
	"bytes"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"testing"
)

func TestSpends(t *testing.T) {
	raw, err := os.ReadFile("testdata/vectors.json")
	if err != nil {
		t.Fatal(err)
	}
	if err := check(bytes.NewReader(raw)); err != nil {
		t.Fatal(err)
	}
	var vs []vector
	if err := json.Unmarshal(raw, &vs); err != nil {
		t.Fatal(err)
	}
	for i, v := range vs {
		tag := v.Witness[1][0]
		for j := 0; j < len(v.Witness); j += 2 {
			v.Witness[j][0] ^= 1
			if v.verify(tag) == nil {
				t.Fatalf("vector %d accepted changed signature %d", i, j)
			}
			v.Witness[j][0] ^= 1
		}
		if tag&hybrid != 0 {
			incomplete := v
			incomplete.Witness = v.Witness[:2]
			if incomplete.verify(tag) == nil {
				t.Fatalf("vector %d accepted missing Schnorr witness", i)
			}
		}
		// Recompute the digest for another outpoint, retaining the original signatures.
		v.Index++
		program, err := hex.DecodeString(v.Program)
		if err != nil {
			t.Fatal(err)
		}
		msg, err := spendDigest(v.TxID, v.Index, program)
		if err != nil {
			t.Fatal(err)
		}
		v.Digest = hex.EncodeToString(msg)
		if v.verify(tag) == nil {
			t.Fatalf("vector %d accepted changed outpoint", i)
		}
	}
}

func TestRecovery(t *testing.T) {
	raw, err := os.ReadFile("testdata/recovery.json")
	if err != nil {
		t.Fatal(err)
	}
	var paths map[string]map[string]string
	if err := json.Unmarshal(raw, &paths); err != nil {
		t.Fatal(err)
	}
	if len(paths) != 12 {
		t.Fatal("expected 12 paths")
	}
	for _, tag := range []byte{0x81, 0x82} {
		for i := 0; i < 6; i++ {
			path := fmt.Sprintf("%02x/%d/%d", tag, i/3, i%3)
			f, err := derive(tag, byte(i/3), uint32(i%3))
			if err != nil {
				t.Fatal(err)
			}
			want := paths[path]
			if hex.EncodeToString(f.program()) != want["go"] || hex.EncodeToString(f.xonly) != want["xonly"] {
				t.Fatalf("fixture changed at %s", path)
			}
			if len(want["liboqs"]) != 64 || (want["liboqs"] == want["go"]) != (tag == 0x81) {
				t.Fatalf("unexpected provider comparison at %s", path)
			}
		}
	}
}
