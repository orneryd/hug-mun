// One ephemeral NornicDB per question. No reference labels enter this process.
package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"slices"
	"time"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/edgelink"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type props = map[string]any
type report struct {
	ID, Text string
	Turn     int
	Vector   []float32
}

// A measure is an unverified annotation on an ASSERTS edge. Its positions
// count Unicode code points in that assertion, not bytes in the report.
type measure struct {
	Start, End       int
	Raw, Unit, Value string
	Activity         []string
	Qualified        bool
}

func annotations(text string, items []measure) props {
	if len(items) == 0 {
		return nil
	}
	chars := []rune(text)
	for _, item := range items {
		require(item.Start >= 0 && item.Start < item.End && item.End <= len(chars))
		require(string(chars[item.Start:item.End]) == item.Raw && item.Unit != "" && item.Value != "")
	}
	raw, err := json.Marshal(items)
	must(err)
	return props{"proposedMeasurements": string(raw)}
}

// An action is a cue to read a passage. It never changes trusted state.
type action struct {
	Start, End           int
	Raw, Predicate, Kind string
	Context              []string
	Qualified            bool
}

func claimProps(text string, items []measure, actions []action) props {
	p := annotations(text, items)
	if len(actions) == 0 {
		return p
	}
	chars := []rune(text)
	end := 0
	for _, a := range actions {
		require(a.Start >= end && a.Start < a.End && a.End <= len(chars))
		require(string(chars[a.Start:a.End]) == a.Raw && a.Predicate != "" && (a.Kind == "verb" || a.Kind == "noun" || a.Kind == "suffix"))
		end = a.End
	}
	if p == nil {
		p = props{}
	}
	data, err := json.Marshal(actions)
	must(err)
	p["proposedActions"] = string(data)
	return p
}

type request struct {
	Actions         map[string][]action
	Inspect         bool
	ExpandFirst     bool
	LinksOnly       bool
	Evidence        map[string][]measure
	Query           string
	Vector          []float32
	Reports         []report
	Links, Adjacent [][2]string
	Cut             int
}
type response struct {
	Live                             [][2]string `json:",omitempty"`
	Expanded                         []string    `json:",omitempty"`
	Flat, Joint, Destination, Recent []string
	Checked                          int
}

func must(err error) {
	if err != nil {
		panic(err)
	}
}
func require(ok bool) {
	if !ok {
		panic("invalid graph or result")
	}
}
func instant(turn int) string { return time.Unix(1704067200+int64(turn), 0).UTC().Format(time.RFC3339) }

// firstPair checks one-hop provenance from either end. Both assertions must
// be readable in this fixture. Local ordinals are not event timestamps.
func firstPair(ctx context.Context, g storage.Engine, ranked []string, at time.Time) []string {
	for _, id := range ranked {
		var candidate []string
		for _, incoming := range []bool{false, true} {
			paths, err := edgelink.Read(ctx, g, storage.EdgeID("claim-"+id), "CANDIDATE", incoming)
			must(err)
			for _, p := range paths {
				props := p.Relation.Properties
				lo, hi, hasEnd, ok := storage.ReadTemporalBounds(props["validFrom"], props["validTo"])
				if !ok || lo.IsZero() || !hasEnd || at.Before(lo) || !at.Before(hi) {
					continue
				}
				if candidate != nil {
					return nil
				}
				endpoints := []*storage.Edge{p.Source, p.Target}
				for _, edge := range endpoints {
					if edge.Type != "ASSERTS" || edge.ID != storage.EdgeID("claim-"+string(edge.StartNode)) {
						return nil
					}
					_, err := g.GetNode(ctx, edge.StartNode)
					if err != nil {
						if errors.Is(err, storage.ErrNotFound) {
							return nil
						}
						must(err)
					}
					candidate = append(candidate, string(edge.StartNode))
				}
			}
		}
		if candidate != nil {
			return candidate
		}
	}
	return nil
}

func run(r request) response {
	ctx := context.Background()
	owner := storage.NewMemoryEngine()
	defer func() { must(owner.Close()) }()
	g := storage.NewNamespacedEngine(owner, "blind")
	dims := len(r.Vector)
	require(dims > 0 && len(r.Reports) <= 100 && len(r.Reports) > 0)
	exec := cypher.NewStorageExecutor(g)
	svc := search.NewService(g, dims, nil)
	defer func() { must(svc.Close()) }()
	exec.SetSearchService(svc)
	nodes := make([]*storage.Node, 0, 2*len(r.Reports))
	edges := make([]*storage.Edge, 0, len(r.Reports))
	turns := map[string]int{}
	for _, row := range r.Reports {
		require(row.ID != "" && turns[row.ID] == 0 && row.Turn > 0 && row.Turn <= r.Cut && len(row.Vector) == dims)
		turns[row.ID] = row.Turn
		a, b := storage.NodeID(row.ID), storage.NodeID("body-"+row.ID)
		nodes = append(nodes, &storage.Node{ID: a, Labels: []string{"Report"}, Properties: props{"title": row.ID, "content": row.Text}, ChunkEmbeddings: [][]float32{row.Vector}}, &storage.Node{ID: b, Labels: []string{"Source"}})
		edges = append(edges, &storage.Edge{ID: storage.EdgeID("claim-" + row.ID), StartNode: a, EndNode: b, Type: "ASSERTS", Properties: claimProps(row.Text, r.Evidence[row.ID], r.Actions[row.ID])})
	}
	err := g.BulkCreateNodes(ctx, nodes)
	must(err)
	must(g.BulkCreateEdges(ctx, edges))
	confirm := func(id, field string, items any) {
		require(turns[id] > 0)
		stored, e := g.GetEdge(ctx, storage.EdgeID("claim-"+id))
		must(e)
		want, e := json.Marshal(items)
		must(e)
		require(stored.Properties[field] == string(want))
	}
	for id, items := range r.Evidence {
		require(len(items) > 0)
		confirm(id, "proposedMeasurements", items)
	}
	for id, items := range r.Actions {
		require(len(items) > 0)
		confirm(id, "proposedActions", items)
	}
	for _, kind := range []string{"CANDIDATE", "ADJACENT"} {
		links := r.Links
		if kind == "ADJACENT" {
			links = r.Adjacent
		}
		for i, p := range links {
			require(turns[p[0]] > turns[p[1]] && turns[p[1]] > 0)
			l := edgelink.Link{ID: storage.EdgeID(fmt.Sprint(kind, i)), Type: kind, From: storage.EdgeID("claim-" + p[0]), To: storage.EdgeID("claim-" + p[1]), Properties: props{"validFrom": instant(turns[p[0]]), "validTo": instant(r.Cut + 1)}}
			must(l.Create(ctx, g))
		}
	}
	// Rebuild the supplied shortlist and check reachability without reranking.
	if r.LinksOnly {
		at, err := time.Parse(time.RFC3339, instant(r.Cut))
		must(err)
		var result response
		for _, p := range r.Links {
			x := firstPair(ctx, g, []string{p[0]}, at)
			y := firstPair(ctx, g, []string{p[1]}, at)
			if slices.Equal(x, p[:]) && slices.Equal(y, p[:]) {
				result.Live = append(result.Live, p)
			}
		}
		return result
	}
	must(svc.BuildIndexes(ctx))
	values := make([]any, dims)
	for i, v := range r.Vector {
		values[i] = float64(v)
	}
	var res response
	get := func(kind string, joint bool) []string {
		req := props{"query": r.Query, "types": []any{"Report"}, "limit": int64(100), "minRRFScore": 0.0, "embedding": values}
		if kind != "" {
			req["guided"] = props{"type": kind, "pool": int64(100), "width": int64(32), "joint": joint, "fields": false, "asOf": instant(r.Cut)}
		}
		rows, e := exec.Execute(ctx, "CALL db.retrieve($req) YIELD node RETURN node.title AS id", props{"req": req})
		must(e)
		keys := []string{}
		for _, row := range rows.Rows {
			k := row[0].(string)
			require(turns[k] > 0 && !slices.Contains(keys, k))
			keys = append(keys, k)
		}
		if kind != "" && len(keys) > 0 {
			require(len(keys) >= 2 && turns[keys[0]] > turns[keys[1]])
			paths, e := edgelink.Read(ctx, g, storage.EdgeID("claim-"+keys[0]), kind, false)
			must(e)
			valid := false
			for _, path := range paths {
				if path.Target.ID == storage.EdgeID("claim-"+keys[1]) {
					valid = true
				}
			}
			require(valid)
			res.Checked++
			require(len(keys) == len(res.Flat))
			for _, k := range keys {
				require(slices.Contains(res.Flat, k))
			}
		}
		return keys
	}
	res.Flat = get("", false)
	if r.ExpandFirst {
		at, err := time.Parse(time.RFC3339, instant(r.Cut))
		must(err)
		res.Expanded = firstPair(ctx, g, res.Flat, at)
	}
	res.Joint = get("CANDIDATE", true)
	// Inspect distinct paths without treating a shared starting point as
	// a unique identity. Every link must match by both claim IDs and asOf.
	if r.Inspect {
		at, err := time.Parse(time.RFC3339, instant(r.Cut))
		must(err)
		for _, pair := range r.Links {
			from, to := storage.EdgeID("claim-"+pair[0]), storage.EdgeID("claim-"+pair[1])
			paths, e := edgelink.Read(ctx, g, from, "CANDIDATE", false)
			must(e)
			for _, p := range paths {
				if p.Source.ID != from || p.Target.ID != to {
					continue
				}
				attrs := p.Relation.Properties
				lo, hi, closed, ok := storage.ReadTemporalBounds(attrs["validFrom"], attrs["validTo"])
				if ok && !lo.IsZero() && closed && !at.Before(lo) && at.Before(hi) {
					res.Live = append(res.Live, pair)
					break
				}
			}
		}
		return res
	}
	res.Destination = get("CANDIDATE", false)
	res.Recent = get("ADJACENT", true)
	return res
}
func main() {
	require(os.Getenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED") == "true")
	dec, enc := json.NewDecoder(os.Stdin), json.NewEncoder(os.Stdout)
	for {
		var r request
		if err := dec.Decode(&r); err == io.EOF {
			return
		} else {
			must(err)
		}
		must(enc.Encode(run(r)))
	}
}
