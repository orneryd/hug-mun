// Offline inference on blind, archived retrieval windows. The answer key is not an input.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"github.com/orneryd/nornicdb/experiments/evidence/graphrows"
	"os"
	"slices"
	"sync"
)

type job struct {
	Key, Prompt string
	Scores      [][3]float64
}
type record struct {
	Key    string
	Logits []float64
	Picked int
}

func must(err error) {
	if err != nil {
		panic(err)
	}
}
func main() {
	m, err := graphrows.Open(os.Args[1])
	must(err)
	defer m.Close()
	raw, err := os.ReadFile(os.Args[2])
	must(err)
	var jobs []job
	must(json.Unmarshal(raw, &jobs))
	answers := make([]record, len(jobs))
	task := make(chan int)
	var group sync.WaitGroup
	for range 4 {
		group.Go(func() {
			for i := range task {
				j := jobs[i]
				b := make([]float64, len(j.Scores))
				for k, v := range j.Scores {
					b[k] = v[2]
				}
				lo, hi := slices.Min(b), slices.Max(b)
				for k, v := range b {
					b[k] = 0
					if hi > lo {
						b[k] = 2 * (v - lo) / (hi - lo)
					}
				}
				id, z, err := m.Select(context.Background(), j.Prompt, b)
				must(err)
				answers[i] = record{j.Key, z, id}
			}
		})
	}
	for i := range jobs {
		if i%30 == 0 {
			fmt.Fprintln(os.Stderr, i)
		}
		task <- i
	}
	close(task)
	group.Wait()
	f, err := os.Create(os.Args[3])
	must(err)
	must(json.NewEncoder(f).Encode(answers))
	must(f.Close())
}
