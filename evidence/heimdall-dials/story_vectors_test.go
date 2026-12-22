//go:build storykeys

package main

import (
	"bufio"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"testing"
)

// Cache only local BGE outputs. The experiment has no chat-model dependency.
func TestStoryVectors(t *testing.T) {
	storyVectors(t, "100K-03", "100K-15", "fiction")
}

func TestBlindVectors(t *testing.T) {
	if os.Getenv("BLIND_RUN") != "1" {
		t.Skip("requires frozen inputs")
	}
	storyVectors(t, "100K-05", "100K-14", "fiction")
}

func TestDualVectors(t *testing.T) {
	if os.Getenv("DUAL_RUN") != "1" {
		t.Skip("requires frozen input")
	}
	storyVectors(t, "100K-01", "100K-02", "100K-05", "fiction")
}

func TestTreeVectors(t *testing.T) {
	if os.Getenv("TREE_RUN") != "1" {
		t.Skip("requires frozen inputs")
	}
	scopes := []string{"100K-01", "100K-02", "100K-08", "100K-13", "fiction"}
	if os.Getenv("MULTI_RUN") == "1" {
		scopes = append(scopes, "100K-07", "100K-17")
	}
	if os.Getenv("RANK_CHAINS") == "1" {
		scopes = append(scopes, "100K-06", "100K-09")
	}
	storyVectors(t, scopes...)
}

func storyVectors(t *testing.T, histories ...string) {
	dir := os.Getenv("STORY_DIR")
	if dir == "" {
		t.Skip("private replay input required")
	}
	out := map[string][]float64{}
	for _, scope := range histories {
		var texts []string
		path := filepath.Join(dir, scope)
		if scope != "fiction" {
			readData(t, path+".questions", &texts)
		} else {
			if os.Getenv("TREE_RUN") == "1" {
				readData(t, path+".questions", &texts)
			}
			texts = append(texts, "What colors were reported near Birch?", "What was seen at Canal?", "When did the report about the Old Mill arrive?")
		}
		f, e := os.Open(path + ".jsonl")
		if e != nil {
			t.Fatal(e)
		}
		s := bufio.NewScanner(f)
		s.Buffer(nil, 8<<20)
		for s.Scan() {
			var v struct{ Speaker, Text string }
			if e = json.Unmarshal(s.Bytes(), &v); e != nil {
				t.Fatal(e)
			}
			if v.Speaker != "assistant" {
				texts = append(texts, v.Text)
			}
		}
		if e := s.Err(); e != nil {
			t.Fatal(e)
		}
		f.Close()
		for batch := range slices.Chunk(texts, 8) {
			vs, e := embed(t.Context(), batch)
			if e != nil {
				t.Fatal(scope, e)
			}
			for i, v := range vs {
				out[fmt.Sprintf("%x", sha256.Sum256([]byte(batch[i])))] = v
			}
		}
	}
	saveData(t, filepath.Join(dir, "vectors.json"), out)
	t.Log("distinct text vectors", len(out))
}
