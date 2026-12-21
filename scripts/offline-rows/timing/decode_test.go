// Compile next to an unmodified copy of graphrows/model.go. This measures
// the recurrent decoder, not the manager's one-token reference contract.
package graphrows

import (
	"fmt"
	"os"
	"slices"
	"testing"
	"time"
)

func TestDecodeSpeed(t *testing.T) {
	m, err := load(os.Getenv("HGRN_IMAGE"))
	if err != nil {
		t.Fatal(err)
	}
	prompt, err := m.encode("The day after Monday is")
	if err != nil {
		t.Fatal(err)
	}
	var want []int
	for round := -1; round < 3; round++ {
		s := new(state)
		for _, v := range prompt[:len(prompt)-1] {
			if _, err := m.step(t.Context(), s, v); err != nil {
				t.Fatal(err)
			}
		}
		id := prompt[len(prompt)-1]
		output := make([]int, 32)
		logits := make([]float32, classes)
		start := time.Now()
		for j := range output {
			y, err := m.step(t.Context(), s, id)
			if err != nil {
				t.Fatal(err)
			}
			project(y, m.head, logits, nil)
			id = slices.Index(logits, slices.Max(logits))
			output[j] = id
		}
		elapsed := time.Since(start)
		if round < 0 {
			want = output
		}
		if output[0] != 272 || !slices.Equal(want, output) {
			t.Fatal(output)
		}
		fmt.Printf("DECODE %d %d %d\n", round, len(output), elapsed.Microseconds())
	}
}
