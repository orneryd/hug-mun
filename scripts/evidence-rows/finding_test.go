package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"testing"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type packet struct {
	Slot, Field, Status, Need, Basis string
	Since                            int64
	Stop                             *int64
	Value                            *string
	Alternatives                     []string
}

func TestAsOfRows(t *testing.T) {
	dir := folder(t)
	var packets []packet
	readFixture(dir, "views.json", &packets)
	query, err := os.ReadFile(filepath.Join(dir, "asof.cypher"))
	check(err)
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	exec := cypher.NewStorageExecutor(g.g)
	groups := map[[2]string][]packet{}
	for _, r := range packets {
		key := [2]string{r.Slot, r.Field}
		groups[key] = append(groups[key], r)
		p := props{"slot": r.Slot, "field": r.Field, "status": r.Status, "need": r.Need, "basis": r.Basis, "since": r.Since, "alternatives": r.Alternatives}
		if r.Stop != nil {
			p["stop"] = *r.Stop
		}
		if r.Value != nil {
			p["value"] = *r.Value
		}
		g.node(storage.NodeID(g.id()), "Finding", p)
	}
	checks, empty := 0, 0
	for key, group := range groups {
		var ticks []int64
		for j, r := range group {
			ticks = append(ticks, r.Since-1, r.Since)
			if j > 0 {
				require(group[j-1].Stop != nil && *group[j-1].Stop == r.Since)
			}
		}
		ticks = append(ticks, 32)
		slices.Sort(ticks)
		for _, at := range slices.Compact(ticks) {
			res, err := exec.Execute(ctx, string(query), props{"slot": key[0], "field": key[1], "known": at})
			check(err)
			var want [][]any
			for _, r := range group {
				if r.Since <= at && (r.Stop == nil || at < *r.Stop) {
					want = append(want, []any{r.Status, r.Value, r.Alternatives, r.Need, r.Basis, r.Since})
				}
			}
			checks++
			if len(want) == 0 {
				require(len(res.Rows) == 0)
				empty++
				continue
			}
			got, _ := json.Marshal(res.Rows)
			expected, _ := json.Marshal(want)
			if len(want) != 1 || string(got) != string(expected) {
				t.Fatalf("%v at %d: got %s want %s", key, at, got, expected)
			}
		}
	}
	require(len(groups) == 208 && empty == 208)
	t.Logf("rows=%d fields=%d reads=%d absent=%d", len(packets), len(groups), checks, empty)

	var examples []struct {
		Question, Slot, Field string
		Known                 int64
	}
	readFixture(dir, "examples-in.json", &examples)
	states := []string{"single_origin", "corroborated", "conflict", "corroborated", "single_origin", "stale", "conditional", "open", "open"}
	require(len(examples) == len(states))
	var samples []props
	for j, x := range examples {
		params := props{"slot": x.Slot, "field": x.Field, "known": x.Known}
		res, err := exec.Execute(ctx, string(query), params)
		check(err)
		require(len(res.Rows) == 1)
		r := res.Rows[0]
		require(r[0] == states[j])
		if j == 1 || j == 3 {
			require(r[1] == "Cedar")
		} else if j == 6 {
			require(r[1] == "10")
		} else {
			require(r[1] == nil)
		}
		if j == 8 {
			require(len(r[2].([]any)) == 8)
		}
		samples = append(samples, props{"question": x.Question, "params": params, "status": r[0], "value": r[1], "alternatives": r[2], "next": r[3], "basis": json.RawMessage(r[4].(string)), "since": r[5]})
	}
	if os.Getenv("SAVE_EXAMPLES") == "1" {
		raw, err := json.MarshalIndent(samples, "", "  ")
		check(err)
		check(os.WriteFile(filepath.Join(dir, "examples.json"), append(raw, '\n'), 0600))
	}
}
