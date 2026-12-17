// Command ledgerprobe executes a trusted local JSONL study plan in one temporary
// NornicDB database. It reads no files from the plan and opens no listener.
// Example input: {"query":"RETURN $v","params":{"v":1}}
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"strings"
	"time"

	nd "github.com/orneryd/nornicdb/pkg/nornicdb"
)

type request struct {
	Query  string         `json:"query"`
	Params map[string]any `json:"params"`
	Mark   string         `json:"mark"`
	AsOf   string         `json:"asof"`
}

type response struct {
	Rows  [][]any `json:"rows"`
	Error string  `json:"error,omitempty"`
}

// Preserve integer LIMIT, sequence and offset parameters without a float64 round trip.
func normalize(m map[string]any) error {
	for k, v := range m {
		n, err := scalar(v)
		if err != nil {
			return err
		}
		m[k] = n
	}
	return nil
}
func scalar(x any) (any, error) {
	switch n := x.(type) {
	case json.Number:
		if strings.ContainsAny(n.String(), ".eE") {
			return n.Float64()
		}
		return n.Int64()
	case map[string]any:
		return n, normalize(n)
	case []any:
		for i, v := range n {
			parsed, err := scalar(v)
			if err != nil {
				return nil, err
			}
			n[i] = parsed
		}
	}
	return x, nil
}

func execute(ctx context.Context, db *nd.DB, input io.Reader, output io.Writer) error {
	dec := json.NewDecoder(bufio.NewReader(input))
	dec.DisallowUnknownFields()
	dec.UseNumber()
	enc := json.NewEncoder(output)
	marks := map[string]time.Time{}
	for {
		var q request
		if err := dec.Decode(&q); err == io.EOF {
			return nil
		} else if err != nil {
			return err
		}
		if err := normalize(q.Params); err != nil {
			return err
		}
		var result response
		if q.Mark != "" {
			if _, exists := marks[q.Mark]; exists || q.Query != "" || q.AsOf != "" {
				return fmt.Errorf("invalid mark")
			}
			marks[q.Mark] = time.Now().UTC()
		} else {
			if q.AsOf != "" {
				at, ok := marks[q.AsOf]
				if !ok {
					return fmt.Errorf("unknown mark")
				}
				if q.Params == nil {
					q.Params = map[string]any{}
				}
				q.Params["recordedAt"] = at
			}
			r, err := db.ExecuteCypher(ctx, q.Query, q.Params)
			if err != nil {
				result.Error = err.Error()
			} else {
				result.Rows = r.Rows
			}
		}
		if err := enc.Encode(result); err != nil {
			return err
		}
	}
}

func run(input io.Reader, output io.Writer) error {
	dir, err := os.MkdirTemp("", "ledger-probe-")
	if err != nil {
		return err
	}
	defer os.RemoveAll(dir)
	cfg := nd.DefaultConfig()
	cfg.Database.EncryptionMode = "plaintext"
	cfg.Database.AsyncWritesEnabled = false
	cfg.Database.MVCCRetentionMaxVersions = 16
	cfg.Memory.EmbeddingEnabled = false
	cfg.Memory.AutoLinksEnabled = false
	db, err := nd.Open(dir, cfg)
	if err != nil {
		return err
	}
	defer db.Close()
	return execute(context.Background(), db, input, output)
}

func main() {
	if err := run(os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
