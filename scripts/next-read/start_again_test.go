package main

import (
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"testing"
)

type seedPlan struct {
	Report []string
	Cut    int
}

// This is a second independent build. Its search service must reproduce
// each original pool. A new seed cannot previously have been displayed.
func TestRestart(t *testing.T) {
	dir := folder(t)
	files, err := filepath.Glob(filepath.Join(dir, "seeds", "*.json"))
	check(err)
	require(len(files) == 100)
	dest := filepath.Join(dir, "restart")
	check(os.Mkdir(dest, 0700))
	holds := 0
	for _, path := range files {
		name := filepath.Base(path)
		var in input
		var plan []seedPlan
		var steps []followStep
		var original struct{ More []map[string]json.RawMessage }
		readFixture(dir, "input/"+name, &in)
		readFixture(dir, "queries/"+name, &steps)
		readFixture(dir, "seeds/"+name, &plan)
		readFixture(dir, "projected/"+name, &original)
		require(len(steps) == 40 && len(plan) == 40 && len(original.More) == 40)
		tasks := []followStep{}
		for i, s := range steps {
			shown := plan[i].Report
			require(len(shown) <= s.Cut && s.Cut == plan[i].Cut && len(shown) == min(s.Cut, len(in.Reports)))
			for _, mode := range []string{"whole", "part"} {
				next := followStep{Index: s.Index, Cut: s.Cut}
				if s.Query != "" {
					var before struct{ Base, Wide []string }
					check(json.Unmarshal(original.More[i][mode], &before))
					require(slices.Equal(s.Base, before.Base))
					for _, id := range before.Wide {
						if !slices.Contains(shown, id) {
							next.Base = append(next.Base, id)
						}
						if len(next.Base) == 4 {
							break
						}
					}
					if len(next.Base) > 0 {
						next.Query = s.Query
						if mode == "whole" {
							next.Query = in.Questions[s.Index].Text
						}
					}
				}
				tasks = append(tasks, next)
			}
		}
		result, n := additional(in, tasks, true)
		holds += n
		data, err := json.Marshal(result)
		check(err)
		check(os.WriteFile(filepath.Join(dest, name), data, 0600))
		t.Log(name, n)
	}
	require(holds == 57)
}
