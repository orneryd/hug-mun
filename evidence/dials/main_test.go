package main

import (
	"github.com/stretchr/testify/require"
	"math"
	"slices"
	"testing"
)

func TestFunctions(t *testing.T) {
	require.Equal(t, "hugmun", Plugin.Name())
	require.Equal(t, "function", Plugin.Type())
	require.Equal(t, "0.1.0", Plugin.Version())
	require.Len(t, Plugin.Functions(), 2)
	x := []float64{3, 0, 0, 1, 0, 0}
	y := slices.Clone(x)
	for range 3 {
		t.Run("shared", func(t *testing.T) {
			t.Parallel()
			got, err := channels(x, x)
			require.NoError(t, err)
			require.InDeltaSlice(t, []float64{1, 1, math.Sqrt(.5), 1, 1, 0}, got, 1e-12)
			require.Equal(t, y, x)
		})
	}
	v, err := channels(make([]float64, 6), x)
	require.NoError(t, err)
	require.Equal(t, make([]float64, 6), v)
	for _, input := range [][]float64{nil, {1, 2}, {1, 0, 1}, {math.NaN(), 1, 0, 0, 0, 0}} {
		_, err := channels(input, x)
		require.Error(t, err)
	}
}

func TestLogits(t *testing.T) {
	p := make([]float64, 19)
	p[0], p[10], p[18] = 2, 1, 3
	sim := []float64{1, 0, 0}
	ctx := []float64{0, 1}
	got, err := dials(sim, []float64{1, 0, 2, 1}, ctx, p)
	require.NoError(t, err)
	require.InDeltaSlice(t, []float64{2.0/61 + 1.0/62, 2, 2, 1.0 / 3, 1.0 / 3, 1.0 / 3}, got, 1e-12)
	for _, v := range []float64{-1, .5, math.NaN(), math.Inf(1)} {
		_, err := dials(sim, []float64{0, 0, 0, v}, ctx, p)
		require.Error(t, err)
	}
	p[15] = math.Inf(-1)
	_, err = dials(sim, make([]float64, 4), ctx, p)
	require.Error(t, err)
}
