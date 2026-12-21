package graphrows

import (
	"fmt"
	"github.com/stretchr/testify/require"
	"os"
	"strconv"
	"strings"
	"testing"
	"time"
)

func TestMemoryWindow(t *testing.T) {
	n, err := strconv.Atoi(os.Getenv("ROW_TOKENS"))
	require.NoError(t, err)
	if n == 0 {
		return
	}
	m, err := Open(os.Getenv("HGRN_IMAGE"))
	require.NoError(t, err)
	defer m.Close()
	if n == 1 {
		return
	}
	// BOS plus one leading space marker and one token per digit.
	q := strings.Repeat("1", n-2)
	for j := 0; j < 4; j++ {
		start := time.Now()
		pick, _, err := m.Select(t.Context(), q, []float64{0, 0, 0, 0, 0})
		if n == 513 {
			require.ErrorContains(t, err, "512 tokens")
			return
		}
		require.NoError(t, err)
		fmt.Println("SAMPLE", n, j, pick, time.Since(start).Microseconds())
	}
}
