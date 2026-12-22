package main

import (
	"fmt"
	"path/filepath"
	"strconv"
	"testing"
)

type oldOrder struct {
	IDs     []string
	Dynamic [][]int
}
type oldRead struct {
	Added struct{ Activity, Near []string }
}
type tails struct {
	order oldOrder
	more  []oldRead
}

func loadTail(t *testing.T, root, name string) *tails {
	a := new(tails)
	readData(t, filepath.Join(root, "order", name+".json"), &a.order)
	readData(t, filepath.Join(root, "reads", name+".json"), &a.more)
	return a
}

// Evaluate frozen group membership without using the labels to choose a stop.
// Count every member of the group in which the last citation appears.
func (a *tails) curve(t *testing.T, r evidenceRead, need []string, m map[string]int) {
	if len(need) == 0 {
		return
	}
	if len(a.order.IDs) != r.History || len(a.order.Dynamic[r.Index]) != r.History {
		t.Fatal("bad history")
	}
	rank := map[string]int{}
	for j, id := range a.order.IDs {
		if pos := a.order.Dynamic[r.Index][j]; pos > 0 {
			rank[id] = pos + 1
		}
	}
	rest := a.more[r.Index].Added
	for _, list := range [][]string{rest.Activity, rest.Near} {
		for _, id := range list {
			if rank[id] == 0 {
				rank[id] = 1 << 50
			}
		}
	}
	for _, name := range []string{"previous", "firstThenPrevious"} {
		if name == "firstThenPrevious" {
			for _, id := range r.First {
				rank[id] = 1
			}
		}
		last := 0
		complete := true
		for _, id := range need {
			if rank[id] == 0 {
				complete = false
				break
			}
			last = max(last, rank[id])
		}
		m[name+"Messages"] += len(rank)
		if !complete {
			m[name+"Missing"]++
			continue
		}
		cut := 0
		for _, v := range rank {
			if v <= last {
				cut++
			}
		}
		if cut > r.History {
			t.Fatal(fmt.Sprint(cut, r.History))
		}
		for _, pct := range []int{10, 25, 50, 75, 90, 95, 99, 100} {
			if 100*cut <= pct*r.History {
				m[name+"By"+strconv.Itoa(pct)]++
			}
		}
	}
}
