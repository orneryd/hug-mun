package attention

import (
	"fmt"
	"math"
	"slices"
	"sync"
	"testing"

	h "github.com/orneryd/nornicdb/pkg/heimdall"
	s "github.com/orneryd/nornicdb/pkg/storage"
	"github.com/stretchr/testify/require"
)

func imported(t *testing.T) (*Index, Plan) {
	t.Helper()
	engine := s.NewMemoryEngine()
	t.Cleanup(func() { require.NoError(t, engine.Close()) })
	p := New(engine)
	require.NoError(t, p.Initialize(h.SubsystemContext{}))
	require.NoError(t, p.Start())
	require.Error(t, p.Start())
	t.Cleanup(func() { require.NoError(t, p.Shutdown()) })
	plan := Plan{Count: 9, Initial: make([]float64, 19)}
	plan.Initial[18] = 1
	for i := range 9 {
		draw := []int{0}
		for j := range 8 {
			draw = append(draw, (i+j+1)%9)
		}
		plan.Draws = append(plan.Draws, draw)
		a, b := s.NodeID(fmt.Sprint("a", i)), s.NodeID(fmt.Sprint("b", i))
		e := &s.Edge{ID: s.EdgeID(fmt.Sprint(i)), Type: "INDEX_SUPPORT", StartNode: a, EndNode: b}
		p.edge(e)
		p.edge(e)
		x := []float64{1, 0, 1, 0, 0, 0}
		if i%2 == 1 {
			x[2], x[3] = 0, 1
		}
		var frame any = x
		if i == 0 {
			frame = []any{1.0, 0.0, 1.0, 0.0, 0.0, 0.0}
		}
		p.node(&s.Node{ID: a, Labels: []string{"IndexAction"}, Properties: map[string]any{"ordinal": int64(i), "frame": frame}})
		clear(x)
		p.node(&s.Node{ID: b, Labels: []string{"IndexSource"}, Properties: map[string]any{"ordinal": int64(i)}})
	}
	return p, plan
}

func TestFit(t *testing.T) {
	p, plan := imported(t)
	require.Equal(t, "attention_index", p.Name())
	require.Equal(t, h.PluginTypeHeimdall, p.Type())
	require.NotEmpty(t, p.Version())
	require.NotEmpty(t, p.Summary())
	require.Empty(t, p.Actions())
	require.Empty(t, p.Config())
	require.Empty(t, p.ConfigSchema())
	require.NoError(t, p.Configure(nil))
	require.Empty(t, p.RecentEvents(3))
	require.True(t, p.Health().Healthy)
	p.edge(nil)
	p.node(nil)
	require.Equal(t, 18, p.Metrics()["nodes"])
	require.Equal(t, 9, p.Metrics()["edges"])
	var group sync.WaitGroup
	for range 5 {
		group.Go(func() {
			for range 100 {
				p.Weights()
				p.Metrics()
			}
		})
	}
	active, count, err := p.Fit(plan)
	group.Wait()
	require.NoError(t, err)
	require.Equal(t, 9, active)
	require.Equal(t, 9, count)
	weights := p.Weights()
	require.Equal(t, plan.Initial[:12], weights[:12])
	require.Greater(t, weights[18], 1.0)
	clear(weights)
	require.Greater(t, p.Weights()[18], 1.0)
	_, _, err = p.Fit(plan)
	require.Error(t, err)
	require.NoError(t, p.Stop())
	require.Nil(t, p.Weights())
	require.False(t, p.Health().Healthy)
}

func TestReject(t *testing.T) {
	for _, bad := range []func(*Index, *Plan){
		func(p *Index, q *Plan) { q.Initial = nil },
		func(p *Index, q *Plan) { q.Initial[1] = math.NaN() },
		func(p *Index, q *Plan) { delete(p.edges, "2") },
		func(p *Index, q *Plan) { p.edges["2"] = link{"a2", "b1"} },
		func(p *Index, q *Plan) { p.edge(&s.Edge{ID: "2", Type: "INDEX_SUPPORT"}) },
		func(p *Index, q *Plan) { p.nodes["a1"] = item{1, []float64{0, 1, 0}} },
		func(p *Index, q *Plan) { q.Draws = nil },
		func(p *Index, q *Plan) { q.Draws = append(q.Draws, q.Draws[0]) },
		func(p *Index, q *Plan) { q.Draws[0][0] = 2 },
		func(p *Index, q *Plan) { q.Draws[0][1] = 0 },
		func(p *Index, q *Plan) { p.nodes["a0"].frame[0] = math.Inf(1) },
		func(p *Index, q *Plan) { p.nodes["a0"].frame[3] = 1 },
		func(p *Index, q *Plan) { p.node(&s.Node{Labels: []string{"IndexSource"}}) },
	} {
		p, plan := imported(t)
		bad(p, &plan)
		_, _, err := p.Fit(plan)
		require.Error(t, err)
		require.Nil(t, p.Weights())
	}
	for _, v := range []any{true, []float64{0}, []any{true}, []float64{0, 0, 0}} {
		p, plan := imported(t)
		p.node(&s.Node{ID: "a1", Labels: []string{"IndexAction"}, Properties: map[string]any{"ordinal": int64(1), "frame": v}})
		_, _, err := p.Fit(plan)
		require.Error(t, err)
	}
	_, n, err := examples([][]float64{make([]float64, 3), slices.Clone([]float64{0, 1, 0})}, nil)
	require.Error(t, err)
	require.Zero(t, n)
}
