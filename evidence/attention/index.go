// Package attention hosts a single-import, single-namespace Heimdall subsystem.
// The embedded host supplies the scoped storage engine. Only creates are admitted.
package attention

import (
	"errors"
	"fmt"
	"math"
	"slices"
	"sync"

	h "github.com/orneryd/nornicdb/pkg/heimdall"
	s "github.com/orneryd/nornicdb/pkg/storage"
)

type item struct {
	ordinal int
	frame   []float64
}
type link struct{ from, to s.NodeID }

// Index captures evidence links in either arrival order. Fit closes the import.
type Index struct {
	engine                   s.Engine
	mu                       sync.Mutex
	active, started, stopped bool
	nodes                    map[s.NodeID]item
	edges                    map[s.EdgeID]link
	invalid                  error
	weights                  []float64
}

var _ h.HeimdallPlugin = (*Index)(nil)

func New(engine s.Engine) *Index {
	return &Index{engine: engine, nodes: make(map[s.NodeID]item), edges: make(map[s.EdgeID]link)}
}
func (*Index) Name() string                        { return "attention_index" }
func (*Index) Version() string                     { return "0.1.0" }
func (*Index) Type() string                        { return h.PluginTypeHeimdall }
func (*Index) Description() string                 { return "Masked field retrieval experiment" }
func (*Index) Initialize(h.SubsystemContext) error { return nil }
func (p *Index) Start() error {
	p.mu.Lock()
	if p.started || p.stopped {
		p.mu.Unlock()
		return errors.New("single import only")
	}
	p.active, p.started = true, true
	p.mu.Unlock()
	err := s.SubscribeEvents(p.engine, s.EventHandlers{NodeCreated: p.node, EdgeCreated: p.edge})
	if err != nil {
		p.Stop()
	}
	return err
}
func (p *Index) Stop() error {
	p.mu.Lock()
	defer p.mu.Unlock()
	p.active, p.stopped = false, true
	p.nodes, p.edges, p.weights = nil, nil, nil
	return nil
}
func (p *Index) Shutdown() error { return p.Stop() }
func (p *Index) Status() h.SubsystemStatus {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.stopped {
		return h.StatusStopped
	}
	return h.StatusReady
}
func (p *Index) Health() h.SubsystemHealth {
	status := p.Status()
	return h.SubsystemHealth{Status: status, Healthy: status == h.StatusReady}
}
func (p *Index) Metrics() map[string]any {
	p.mu.Lock()
	defer p.mu.Unlock()
	return map[string]any{"nodes": len(p.nodes), "edges": len(p.edges), "fit": p.weights != nil}
}
func (*Index) Config() map[string]any              { return nil }
func (*Index) Configure(map[string]any) error      { return nil }
func (*Index) ConfigSchema() map[string]any        { return nil }
func (*Index) Actions() map[string]h.ActionFunc    { return nil }
func (p *Index) Summary() string                   { return p.Description() }
func (*Index) RecentEvents(int) []h.SubsystemEvent { return nil }

func (p *Index) node(n *s.Node) {
	p.mu.Lock()
	defer p.mu.Unlock()
	if !p.active || n == nil || len(n.Labels) != 1 || (n.Labels[0] != "IndexAction" && n.Labels[0] != "IndexSource") {
		return
	}
	i, ok := n.Properties["ordinal"].(int64)
	if !ok || i < 0 {
		p.invalid = fmt.Errorf("bad ordinal %T", n.Properties["ordinal"])
		return
	}
	v := item{ordinal: int(i)}
	if n.Labels[0] == "IndexAction" {
		switch x := n.Properties["frame"].(type) {
		case []any:
			v.frame = make([]float64, len(x))
			for j, a := range x {
				f, ok := a.(float64)
				if !ok {
					p.invalid = fmt.Errorf("bad element %T", a)
					return
				}
				v.frame[j] = f
			}
		case []float64:
			v.frame = slices.Clone(x)
		default:
			p.invalid = fmt.Errorf("bad frame %T", x)
			return
		}
		if len(v.frame) == 0 || len(v.frame)%3 != 0 || len(v.frame) > 3*4096 {
			p.invalid = errors.New("invalid dimensions")
			return
		}
	}
	if old, ok := p.nodes[n.ID]; ok && (v.ordinal != old.ordinal || !slices.Equal(v.frame, old.frame)) {
		p.invalid = errors.New("conflicting node")
		return
	}
	p.nodes[n.ID] = v
}
func (p *Index) edge(e *s.Edge) {
	p.mu.Lock()
	defer p.mu.Unlock()
	if !p.active || e == nil || e.Type != "INDEX_SUPPORT" {
		return
	}
	pair := link{e.StartNode, e.EndNode}
	if old, ok := p.edges[e.ID]; ok && old != pair {
		p.invalid = errors.New("conflicting edge")
		return
	}
	p.edges[e.ID] = pair
}

// Weights returns a copy for binding to a trusted query after fitting.
func (p *Index) Weights() []float64 {
	p.mu.Lock()
	defer p.mu.Unlock()
	return slices.Clone(p.weights)
}

// Plan fixes only the starting coefficients and random masking/sampling choices.
// Each draw gives the field to hide followed by eight other active record indices.
type Plan struct {
	Count   int
	Initial []float64
	Draws   [][]int
}

func (p *Index) capture(count int) ([][]float64, error) {
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.invalid != nil {
		return nil, p.invalid
	}
	if !p.active || count < 1 || len(p.edges) != count || len(p.nodes) != 2*count {
		return nil, fmt.Errorf("incomplete import (%d nodes, %d links)", len(p.nodes), len(p.edges))
	}
	frames := make([][]float64, count)
	width := 0
	for _, e := range p.edges {
		a, ok := p.nodes[e.from]
		b, found := p.nodes[e.to]
		if !ok || !found || a.frame == nil || b.frame != nil || a.ordinal != b.ordinal || a.ordinal >= count || frames[a.ordinal] != nil {
			return nil, errors.New("unmatched evidence")
		}
		if width != 0 && width != len(a.frame) {
			return nil, errors.New("inconsistent frames")
		}
		width = len(a.frame)
		frames[a.ordinal] = a.frame
	}
	p.active = false
	p.nodes, p.edges = nil, nil
	return frames, nil
}

// Fit is an explicit ingestion barrier. Never run the optimizer on the writer callback.
func (p *Index) Fit(plan Plan) (int, int, error) {
	if len(plan.Initial) != 19 {
		return 0, 0, errors.New("expected initial model")
	}
	for _, v := range plan.Initial {
		if math.IsNaN(v) || math.Abs(v) > 100 {
			return 0, 0, errors.New("invalid weight")
		}
	}
	frames, err := p.capture(plan.Count)
	if err != nil {
		return 0, 0, err
	}
	samples, n, err := examples(frames, plan.Draws)
	if err != nil {
		return 0, 0, err
	}
	model := fit(samples, plan.Initial)
	p.mu.Lock()
	defer p.mu.Unlock()
	if p.stopped {
		return 0, 0, errors.New("stopped during fit")
	}
	p.weights = model
	return n, len(samples), nil
}
