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

	"github.com/pornin/go-fn-dsa/fndsa"
)

// TestRestoredFalcon holds the message and signature fixed while changing only the verifying key.
func TestRestoredFalcon(t *testing.T) {
	var paths map[string]map[string]string
	var vs []vector
	for name, dst := range map[string]any{"testdata/recovery.json": &paths, "testdata/falcon.json": &vs} {
		data, err := os.ReadFile(name)
		if err != nil {
			t.Fatal(err)
		}
		if err := json.Unmarshal(data, dst); err != nil {
			t.Fatal(err)
		}
	}
	if len(vs) != 6 {
		t.Fatal("expected six confirmed Falcon hybrid spends")
	}
	for i, v := range vs {
		path := fmt.Sprintf("82/%d/%d", i/3, i%3)
		if v.TxID != vs[0].TxID || v.Index != uint32(i) || v.Program != paths[path]["liboqs"] {
			t.Fatalf("unexpected funded program at %s", path)
		}
		// Verify the output commitment, transaction digest, Falcon and Schnorr.
		if err := v.verify(0x82); err != nil {
			t.Fatal(path, err)
		}
		f, err := derive(0x82, byte(i/3), uint32(i%3))
		if err != nil {
			t.Fatal(err)
		}
		if !bytes.Equal(v.Witness[3], f.xonly) || bytes.Equal(v.Witness[1], f.key) ||
			hex.EncodeToString(f.program()) != paths[path]["go"] || v.Program == paths[path]["go"] {
			t.Fatal("unexpected key comparison", path)
		}
		msg, err := hex.DecodeString(v.Digest)
		if err != nil {
			t.Fatal(err)
		}
		if fndsa.Verify(f.key[1:], nil, originalFalcon, msg, v.Witness[0]) {
			t.Fatal("unexpected verification with the locally regenerated public key", path)
		}
		t.Logf("%s  supplied key: PASS  Go-derived key: REJECT  Schnorr key: MATCH", path)
	}
}
