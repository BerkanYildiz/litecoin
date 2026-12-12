// Independent PQDESC check. Only the public 01..01 fixture is supported.
package main

import (
	"bytes"
	"crypto/hkdf"
	"crypto/sha256"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"os"

	"github.com/cloudflare/circl/sign/mldsa/mldsa44"
	"github.com/cloudflare/circl/sign/slhdsa"
)

type testCase struct {
	Algorithm      byte
	Path           string
	Key, Signature []byte
}

func message() []byte {
	tag := sha256.Sum256([]byte("BIP-PQSIG/leaf/v0"))
	dummy := sha256.Sum256([]byte("BIP341-sighash:input0:SIGHASH_ALL"))
	return append(tag[:], dummy[:]...)
}

// Generate signatures over the reference stand-in only, never a user-supplied digest.
func derive(id byte, branch, index uint32) (testCase, error) {
	seed := bytes.Repeat([]byte{1}, 32)
	info := append([]byte("BIP-PQHD/v0/"), id)
	for _, n := range []uint32{360, branch, index} {
		info = binary.BigEndian.AppendUint32(info, n|0x80000000)
	}
	raw, err := hkdf.Key(sha256.New, seed, []byte("BIP-PQHD"), string(info), 128)
	rec := testCase{Algorithm: id, Path: fmt.Sprintf("360h/%dh/%dh", branch, index)}
	if err != nil {
		return rec, err
	}
	if id == 1 {
		pk, sk := mldsa44.NewKeyFromSeed((*[32]byte)(raw[:32]))
		rec.Key = pk.Bytes()
		rec.Signature = make([]byte, mldsa44.SignatureSize)
		err = mldsa44.SignTo(sk, message(), nil, false, rec.Signature)
	} else {
		pk, sk, err := slhdsa.GenerateKey(bytes.NewReader(raw[:48]), slhdsa.SHA2_128s)
		if err != nil {
			return rec, err
		}
		rec.Key, err = pk.MarshalBinary()
		if err != nil {
			return rec, err
		}
		rec.Signature, err = slhdsa.SignDeterministic(&sk, slhdsa.NewMessage(message()), nil)
		return rec, err
	}
	return rec, err
}

func check(c testCase) bool {
	switch c.Algorithm {
	case 1:
		var key mldsa44.PublicKey
		return key.UnmarshalBinary(c.Key) == nil && mldsa44.Verify(&key, message(), nil, c.Signature)
	case 2:
		key := slhdsa.PublicKey{ID: slhdsa.SHA2_128s}
		return key.UnmarshalBinary(c.Key) == nil && slhdsa.Verify(&key, slhdsa.NewMessage(message()), c.Signature, nil)
	}
	return false
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "verify" {
		var data []testCase
		if err := json.NewDecoder(os.Stdin).Decode(&data); err != nil {
			panic(err)
		}
		for _, c := range data {
			if !check(c) {
				panic("signature verification failed")
			}
			c.Signature[0] ^= 1
			if check(c) {
				panic("changed signature accepted")
			}
		}
		fmt.Println(len(data), "signatures verified after PSBT serialization")
		return
	}
	var rows []testCase
	for _, id := range []byte{1, 2} {
		for _, p := range [][2]uint32{{0, 0}, {0, 1}, {1, 0}} {
			rec, err := derive(id, p[0], p[1])
			if err != nil {
				panic(err)
			}
			rows = append(rows, rec)
		}
	}
	if err := json.NewEncoder(os.Stdout).Encode(rows); err != nil {
		panic(err)
	}
}
