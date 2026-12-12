// Copyright (c) 2026 The Litecoin Core developers
// Distributed under the MIT software license, see the accompanying file COPYING.

// Command interop checks a single public regtest fixture. Never use these keys for funds.
package main

import (
	"bytes"
	"crypto"
	"crypto/hmac"
	"crypto/sha256"
	"crypto/sha512"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"slices"

	"github.com/btcsuite/btcd/btcec/v2"
	"github.com/btcsuite/btcd/btcec/v2/schnorr"
	"github.com/cloudflare/circl/sign/mldsa/mldsa44"
	"github.com/pornin/go-fn-dsa/fndsa"
)

const (
	hybrid         = 0x80
	originalFalcon = crypto.Hash(0xffffffff) // v0.2.0 compatibility mode for the Falcon submission
	amount         = 3 * 100_000_000
	fee            = 20_000
)

var suites = []byte{1, 0x81, 2, 0x82}

type vector struct {
	Source  string   `json:"source"`
	TxID    string   `json:"funding_txid"`
	Index   uint32   `json:"vout"`
	Program string   `json:"program"`
	Digest  string   `json:"digest"`
	Witness [][]byte `json:"witness"`
}

func taggedHash(tag string, parts ...[]byte) []byte {
	prefix := sha256.Sum256([]byte(tag))
	h := sha256.New()
	h.Write(prefix[:])
	h.Write(prefix[:])
	for _, part := range parts {
		h.Write(part)
	}
	return h.Sum(nil)
}

// spendDigest implements the BIP341 default hash for this one-input payment.
func spendDigest(txid string, index uint32, program []byte) ([]byte, error) {
	prev, err := hex.DecodeString(txid)
	if err != nil || len(prev) != 32 {
		return nil, errors.New("invalid funding txid")
	}
	slices.Reverse(prev)
	le := binary.LittleEndian
	dest := schnorr.SerializePubKey(btcec.Generator())
	output := le.AppendUint64(nil, amount-fee)
	output = append(output, 34, 0x51, 32)
	output = append(output, dest...)
	msg := le.AppendUint32([]byte{0, 0}, 2) // epoch, hash type, version
	msg = le.AppendUint32(msg, 0)           // locktime
	for _, data := range [][]byte{
		le.AppendUint32(prev, index),
		le.AppendUint64(nil, amount),
		append([]byte{34, 0x54, 32}, program...),
		le.AppendUint32(nil, 0), // sequence
		output,
	} {
		digest := sha256.Sum256(data)
		msg = append(msg, digest[:]...)
	}
	msg = le.AppendUint32(append(msg, 0), 0) // spend type and input index
	return taggedHash("Litecoin/Regtest/PQ/Spend", program, taggedHash("TapSighash", msg)), nil
}

// seed expands only the public 00..1f test pattern from restore.py.
func seed(tag, branch byte, index uint32, purpose string) []byte {
	var backup [32]byte
	for i := range backup {
		backup[i] = byte(i)
	}
	path := append([]byte("Litecoin/Regtest/PQ/Restore/v1"), tag, branch)
	mac := hmac.New(sha512.New, backup[:])
	mac.Write(binary.BigEndian.AppendUint32(path, index))
	mac.Write([]byte(purpose))
	return mac.Sum(nil)
}

type fixture struct {
	key, xonly []byte
	ml         *mldsa44.PrivateKey
	falcon     []byte
	schnorr    *btcec.PrivateKey
}

func derive(tag, branch byte, index uint32) (fixture, error) {
	var f fixture
	pq := seed(tag, branch, index, "/pq")
	switch tag &^ hybrid {
	case 1:
		pk, sk := mldsa44.NewKeyFromSeed((*[32]byte)(pq))
		f.key, f.ml = append([]byte{tag}, pk.Bytes()...), sk
	case 2:
		// The Go keygen reads 32 bytes. liboqs Falcon reads 48.
		input := bytes.NewReader(pq[:48])
		sk, pk, err := fndsa.KeyGen(9, input)
		if err != nil {
			return f, err
		}
		if input.Len() != 16 {
			return f, errors.New("Falcon keygen no longer reads 32 bytes")
		}
		f.key, f.falcon = append([]byte{tag}, pk...), sk
	default:
		return f, errors.New("unknown suite")
	}
	if tag&hybrid != 0 {
		sk, pk := btcec.PrivKeyFromBytes(seed(tag, branch, index, "/schnorr")[:32])
		f.schnorr, f.xonly = sk, schnorr.SerializePubKey(pk)
	}
	return f, nil
}

func (f fixture) program() []byte {
	return taggedHash("Litecoin/Regtest/PQ/Key", f.key, f.xonly)
}

func (f fixture) sign(txid string, index uint32) (vector, error) {
	program := f.program()
	msg, err := spendDigest(txid, index, program)
	if err != nil {
		return vector{}, err
	}
	var sig []byte
	if f.ml != nil {
		sig = make([]byte, mldsa44.SignatureSize)
		err = mldsa44.SignTo(f.ml, msg, nil, true, sig)
	} else {
		sig, err = fndsa.Sign(nil, f.falcon, nil, originalFalcon, msg)
	}
	if err != nil {
		return vector{}, err
	}
	stack := [][]byte{sig, f.key}
	if f.schnorr != nil {
		co, err := schnorr.Sign(f.schnorr, msg)
		if err != nil {
			return vector{}, err
		}
		stack = append(stack, co.Serialize(), f.xonly)
	}
	return vector{"go", txid, index, hex.EncodeToString(program), hex.EncodeToString(msg), stack}, nil
}

// verify checks both signatures against the recomputed message for a hybrid spend.
func (v vector) verify(tag byte) error {
	w := v.Witness
	if (tag&hybrid == 0 && len(w) != 2) || (tag&hybrid != 0 && len(w) != 4) ||
		len(w[1]) < 2 || w[1][0] != tag {
		return errors.New("unexpected witness layout")
	}
	var xonly []byte
	if len(w) == 4 {
		xonly = w[3]
	}
	program := taggedHash("Litecoin/Regtest/PQ/Key", w[1], xonly)
	if hex.EncodeToString(program) != v.Program {
		return errors.New("key commitment mismatch")
	}
	msg, err := spendDigest(v.TxID, v.Index, program)
	if err != nil || hex.EncodeToString(msg) != v.Digest {
		return errors.New("spend digest mismatch")
	}
	pk, sig := w[1][1:], w[0]
	switch tag &^ hybrid {
	case 1:
		var key mldsa44.PublicKey
		if key.UnmarshalBinary(pk) != nil || !mldsa44.Verify(&key, msg, nil, sig) {
			return errors.New("ML-DSA-44 verification failed")
		}
	case 2:
		if len(pk) != 897 || len(sig) != 666 || !fndsa.Verify(pk, nil, originalFalcon, msg, sig) {
			return errors.New("padded Falcon-512 verification failed")
		}
	default:
		return errors.New("unknown suite")
	}
	if len(w) == 4 {
		key, err := schnorr.ParsePubKey(xonly)
		if err != nil {
			return err
		}
		co, err := schnorr.ParseSignature(w[2])
		if err != nil || !co.Verify(msg, key) {
			return errors.New("BIP340 verification failed")
		}
	}
	return nil
}

func check(input io.Reader) error {
	var vs []vector
	if err := json.NewDecoder(input).Decode(&vs); err != nil {
		return err
	}
	if len(vs) != 14 {
		return errors.New("expected eight ordinary and six restored spends")
	}
	for i, v := range vs {
		source, tag := "go", suites[i%len(suites)]
		if i >= 8 {
			source, tag = "restored", 0x81
			f, err := derive(tag, byte((i-8)/3), uint32((i-8)%3))
			if err != nil || hex.EncodeToString(f.program()) != v.Program {
				return fmt.Errorf("restored key mismatch at index %d", i)
			}
		} else if i >= 4 {
			source = "liboqs"
		}
		if v.Source != source || v.Index != uint32(i) || v.TxID != vs[0].TxID {
			return fmt.Errorf("unexpected funding or source at index %d", i)
		}
		if err := v.verify(tag); err != nil {
			return fmt.Errorf("vector %d: %w", i, err)
		}
	}
	return nil
}

func run(args []string) error {
	out := json.NewEncoder(os.Stdout)
	switch {
	case len(args) == 1 && args[0] == "programs":
		programs := make(map[string]map[string]string)
		for _, tag := range suites {
			for branch := byte(0); branch < 2; branch++ {
				for index := uint32(0); index < 3; index++ {
					f, err := derive(tag, branch, index)
					if err != nil {
						return err
					}
					programs[fmt.Sprintf("%02x/%d/%d", tag, branch, index)] = map[string]string{
						"program": hex.EncodeToString(f.program()), "xonly": hex.EncodeToString(f.xonly),
					}
				}
			}
		}
		return out.Encode(programs)
	case len(args) == 2 && args[0] == "sign":
		var vs []vector
		for i, tag := range suites {
			f, err := derive(tag, 0, 0)
			if err != nil {
				return err
			}
			v, err := f.sign(args[1], uint32(i))
			if err != nil {
				return err
			}
			vs = append(vs, v)
		}
		return out.Encode(vs)
	case len(args) == 2 && args[0] == "restore":
		var vs []vector
		for i := uint32(0); i < 6; i++ {
			f, err := derive(0x81, byte(i/3), i%3)
			if err != nil {
				return err
			}
			v, err := f.sign(args[1], 8+i)
			if err != nil {
				return err
			}
			v.Source = "restored"
			vs = append(vs, v)
		}
		return out.Encode(vs)
	case len(args) == 1 && args[0] == "verify":
		return check(os.Stdin)
	default:
		return errors.New("usage: interop programs | sign FUNDING_TXID | restore FUNDING_TXID | verify < vectors.json")
	}
}

func main() {
	if err := run(os.Args[1:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
