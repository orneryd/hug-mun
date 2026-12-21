package main

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"

	"github.com/orneryd/nornicdb/pkg/cypher"
)

func selectedRows(ex *cypher.StorageExecutor, scope string, cutoff int64, values [][]any) {
	d := os.Getenv("FIELD_SELECTION")
	if d == "" || scope == "" {
		return
	}
	var sets [][]string
	readFixture(d, scope+".json", &sets)
	query, err := os.ReadFile(filepath.Join(d, "selected.cypher"))
	check(err)
	var pages [][][]any
	for _, sources := range sets {
		allowed := map[string]bool{}
		args := make([]any, len(sources))
		for j, s := range sources {
			allowed[s] = true
			args[j] = s
		}
		result, err := ex.Execute(ctx, string(query), props{"known": cutoff, "sources": args})
		check(err)
		expected := 0
		for _, x := range values {
			if allowed[x[0].(string)] && seq(x[0].(string)) <= cutoff {
				expected++
			}
		}
		require(len(result.Rows) == expected)
		var last int64 = -1
		rows := make([][]any, 0, expected)
		for _, r := range result.Rows {
			i := r[0].(int64)
			require(i > last && allowed[r[1].(string)])
			last = i
			x := values[i]
			for j, c := range []int{0, 1, 2, 3, 4, 6, 10} {
				want, err := json.Marshal(x[c])
				check(err)
				got, err := json.Marshal(r[j+1])
				check(err)
				require(bytes.Equal(want, got))
			}
			rows = append(rows, r)
		}
		pages = append(pages, rows)
	}
	b, err := json.Marshal(pages)
	check(err)
	err = os.WriteFile(filepath.Join(os.Getenv("TRIAL_DIR"), scope+".rows"), b, 0600)
	check(err)
}
