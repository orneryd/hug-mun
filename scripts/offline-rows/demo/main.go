// The demo owns one isolated in-memory NornicDB and never opens a listener.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"strings"
	"sync/atomic"
	"time"

	"github.com/orneryd/hug-mun/evidence/attention"
	"github.com/orneryd/nornicdb/experiments/evidence/graphrows"
	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type props = map[string]any
type sample struct{ Actor, Action, Past, Object, Day, Place, Status, Entity string }
type view struct {
	query   *cypher.StorageExecutor
	svc     *search.Service
	guided  atomic.Int64
	reached atomic.Int64
}

func (v *view) Query(ctx context.Context, q string, p props) ([]props, error) {
	res, err := v.query.Execute(ctx, q, p)
	if err != nil {
		return nil, err
	}
	var rows []props
	for _, r := range res.Rows {
		row := props{}
		for j, k := range res.Columns {
			row[k] = r[j]
		}
		rows = append(rows, row)
	}
	return rows, nil
}
func (v *view) SearchEvents(ctx context.Context, text string) ([]string, error) {
	o := search.DefaultSearchOptions()
	o.Types = []string{"EVENT"}
	o.Relationships = true
	o.Limit = 32
	result, err := v.svc.Search(ctx, text, nil, o)
	if err != nil {
		return nil, err
	}
	if len(result.Results) == 0 {
		return nil, nil
	}
	seed := result.Results[0].Relationship.ID
	o.Guided, err = search.ParseGuidedTraversal(props{"startId": storage.RelationshipElementID("demo", seed), "type": "PRECEDES", "direction": "both", "width": 16, "maxDepth": 3, "pool": 32}, 32)
	if err != nil {
		return nil, err
	}
	guided, err := v.svc.Search(ctx, text, nil, o)
	if err != nil {
		return nil, err
	}
	v.guided.Add(1)
	v.reached.Add(int64(len(guided.Results)))
	ids := []string{string(seed)}
	for _, set := range []*search.SearchResponse{guided, result} {
		for _, r := range set.Results {
			ids = append(ids, string(r.Relationship.ID))
		}
	}
	return ids, nil
}

func importRows(ctx context.Context, g storage.Engine, v *view, rows []sample) (graphrows.Guidance, graphrows.Guidance, error) {
	if len(rows) < 9 {
		return graphrows.Guidance{}, graphrows.Guidance{}, errors.New("nine examples required")
	}
	p := attention.New(g)
	if err := p.Start(); err != nil {
		return graphrows.Guidance{}, graphrows.Guidance{}, err
	}
	defer p.Stop()
	initial := make([]float64, 19)
	initial[18] = 1
	fixed := graphrows.Guidance{Retrieval: true, Attention: initial}
	plan := attention.Plan{Count: len(rows), Initial: initial}
	for _, q := range []string{"CREATE CONSTRAINT single FOR ()-[r:INDEX_SUPPORT]->() REQUIRE MAX COUNT 1", "CREATE CONSTRAINT periods FOR ()-[e:EVENT]-() REQUIRE temporal.epoch(e.lo,e.hi) GROUP BY e.slot"} {
		if _, err := v.query.Execute(ctx, q, nil); err != nil {
			return fixed, fixed, err
		}
	}
	prev := map[string]storage.EdgeID{}
	features := map[string]int{}
	add := func(id string, label string, attrs props) error {
		_, err := g.CreateNode(ctx, &storage.Node{ID: storage.NodeID(id), Labels: []string{label}, Properties: attrs})
		return err
	}
	edge := func(id string, a, b storage.NodeID, t string, attrs props) error {
		return g.CreateEdge(ctx, &storage.Edge{ID: storage.EdgeID(id), StartNode: a, EndNode: b, Type: t, Properties: attrs})
	}
	for i, r := range rows {
		id := fmt.Sprintf("r%02d", i+1)
		day, err := time.Parse(time.DateOnly, r.Day)
		if err != nil {
			return fixed, fixed, err
		}
		frame := make([]float64, 9*len(rows))
		for j, key := range []string{r.Action, r.Object, r.Actor} {
			if _, ok := features[key]; !ok {
				features[key] = len(features)
			}
			frame[j*3*len(rows)+features[key]] = 1
		}
		if err = add(id+"a", "Actor", props{"name": r.Actor}); err != nil {
			return fixed, fixed, err
		}
		if err = add(id+"b", "Item", props{"name": r.Object, "key": r.Entity}); err != nil {
			return fixed, fixed, err
		}
		content := strings.Join([]string{r.Actor, r.Action, r.Past, r.Object}, " ")
		values := props{"record": id, "source": "source-" + id, "day": r.Day, "action": r.Action, "past": r.Past, "status": r.Status, "place": r.Place, "content": content, "slot": r.Entity + "/" + r.Action, "lo": r.Day, "hi": day.AddDate(0, 0, 1).Format(time.DateOnly)}
		if err = edge(id, storage.NodeID(id+"a"), storage.NodeID(id+"b"), "EVENT", values); err != nil {
			return fixed, fixed, err
		}
		if prior := prev[r.Entity]; prior != "" {
			if err = edge("p"+id, storage.EdgeEndpointID(prior), storage.EdgeEndpointID(storage.EdgeID(id)), "PRECEDES", nil); err != nil {
				return fixed, fixed, err
			}
		}
		prev[r.Entity] = storage.EdgeID(id)
		if r.Status != "verified" {
			continue
		}
		n := len(plan.Draws)
		if err = add(id+"x", "IndexAction", props{"frame": frame, "ordinal": int64(n)}); err != nil {
			return fixed, fixed, err
		}
		if err = add("source-"+id, "IndexSource", props{"ordinal": int64(n)}); err != nil {
			return fixed, fixed, err
		}
		if err = edge("s"+id, storage.NodeID(id+"x"), storage.NodeID("source-"+id), "INDEX_SUPPORT", nil); err != nil {
			return fixed, fixed, err
		}
		plan.Draws = append(plan.Draws, []int{n % 3})
	}
	plan.Count = len(plan.Draws)
	if plan.Count < 9 {
		return fixed, fixed, errors.New("insufficient verified frames")
	}
	for i := range plan.Draws {
		for j := 1; j <= 8; j++ {
			plan.Draws[i] = append(plan.Draws[i], (i+j)%plan.Count)
		}
	}
	n, masked, err := p.Fit(plan)
	if err != nil {
		return fixed, fixed, err
	}
	fmt.Fprintln(os.Stderr, "fit", n, masked, p.Weights()[12:])
	return fixed, graphrows.Guidance{Retrieval: true, Attention: p.Weights()}, nil
}

func run(ctx context.Context, path, fixture string, args []string) error {
	var rows []sample
	data, err := os.ReadFile(fixture)
	if err != nil {
		return err
	}
	if err = json.Unmarshal(data, &rows); err != nil {
		return err
	}
	m, err := graphrows.Open(path)
	if err != nil {
		return err
	}
	defer m.Close()
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := storage.NewNamespacedEngine(db, "demo")
	v := &view{query: cypher.NewStorageExecutor(g)}
	fixed, learned, err := importRows(ctx, g, v, rows)
	if err != nil {
		return err
	}
	v.svc = search.NewService(g, 2, nil)
	defer v.svc.Close()
	v.svc.SetRelationshipFulltextProperties([]string{"content"})
	v.svc.EnableRelationshipSearch(nil)
	v.svc.StartRelationshipIndex()
	enc := json.NewEncoder(os.Stdout)
	for _, q := range args {
		for j, opt := range []graphrows.Guidance{{}, {Retrieval: true}, fixed, learned} {
			name := []string{"plain", "search", "initial", "trained"}[j]
			if mode := os.Getenv("ROW_ARM"); mode != "" && name != mode {
				continue
			}
			opt.ReversePresentation = os.Getenv("ROW_REVERSE") == "1"
			response, err := m.Ask(ctx, v, q, opt)
			if err != nil {
				return err
			}
			if err = enc.Encode(props{"question": q, "arm": name, "columns": response.Columns, "rows": response.Rows, "meta": response.Metadata}); err != nil {
				return err
			}
		}
	}
	fmt.Fprintln(os.Stderr, "guided", v.guided.Load(), "hits", v.reached.Load())
	return nil
}
func main() {
	if len(os.Args) < 4 {
		fmt.Fprintln(os.Stderr, "usage: demo MODEL FIXTURE QUESTION...")
		os.Exit(2)
	}
	if err := os.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true"); err != nil {
		panic(err)
	}
	if err := run(context.Background(), os.Args[1], os.Args[2], os.Args[3:]); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
