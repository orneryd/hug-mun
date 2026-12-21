package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"slices"
	"sort"
	"testing"
	"time"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

// Compiled with the pinned evidence-hold graph.go in a private build folder.
func folder(t *testing.T) string {
	t.Helper()
	p := os.Getenv("TRIAL_DIR")
	if !filepath.IsAbs(p) {
		t.Fatal("TRIAL_DIR must contain the frozen trial")
	}
	t.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true")
	return p
}
func readFixture(dir, name string, v any) {
	b, err := os.ReadFile(filepath.Join(dir, name))
	check(err)
	check(json.Unmarshal(b, v))
}
func readLines[V any](dir, name string) []V {
	f, err := os.Open(filepath.Join(dir, name))
	check(err)
	defer f.Close()
	sc := bufio.NewScanner(f)
	sc.Buffer(nil, 1<<22)
	var out []V
	for sc.Scan() {
		var v V
		check(json.Unmarshal(sc.Bytes(), &v))
		out = append(out, v)
	}
	check(sc.Err())
	return out
}

type version struct{ Lo, Hi, Payload string }
type snapshot struct{ Key, At, Payload string }

func TestKnownAt(t *testing.T) {
	dir := folder(t)
	var data struct {
		Versions map[string][]version
		Checks   []snapshot
	}
	readFixture(dir, "snapshots.json", &data)
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	exec := cypher.NewStorageExecutor(g.g)
	_, err := exec.Execute(ctx, "CREATE CONSTRAINT known FOR ()-[r:DECISION]-() REQUIRE temporal.epoch(r.lo,r.hi) GROUP BY r.slot", nil)
	check(err)
	keys := make([]string, 0, len(data.Versions))
	for k := range data.Versions {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	windows := 0
	for _, k := range keys {
		n := storage.NodeID(k)
		g.node(n, "Source", nil)
		g.add(edge(k, n, n, "REPORT", nil))
		snapshots := data.Versions[k]
		for _, v := range snapshots {
			id := g.id()
			p := props{"slot": k, "lo": v.Lo, "hi": v.Hi, "content": "snapshot", "payload": v.Payload}
			g.add(edge(id, n, n, "DECISION", p))
			g.link(k, id, "SUPPORTED", props{"validFrom": v.Lo, "validTo": v.Hi})
			windows++
		}
		v := snapshots[0]
		attempt := edge(g.id(), n, n, "DECISION", props{"slot": k, "lo": v.Lo, "hi": v.Hi, "payload": "invalid"})
		var violation *storage.ConstraintViolationError
		err := g.g.CreateEdge(ctx, attempt)
		if !errors.As(err, &violation) || violation.Type != storage.ConstraintTemporal {
			t.Fatalf("expected temporal rejection: %v", err)
		}
		_, err = g.g.GetEdge(ctx, attempt.ID)
		require(errors.Is(err, storage.ErrNotFound))
		before, err := time.Parse(time.RFC3339, v.Lo)
		check(err)
		data.Checks = append(data.Checks, snapshot{k, before.Add(-time.Second).Format(time.RFC3339), ""}, snapshot{k, snapshots[len(snapshots)-1].Hi, ""})
	}
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	found, empty := 0, 0
	for _, c := range data.Checks {
		opts := search.DefaultSearchOptions()
		opts.Relationships = true
		opts.Types = []string{"DECISION"}
		opts.Limit = 100
		opts.Guided, err = search.ParseGuidedTraversal(props{"type": "SUPPORTED", "startId": storage.RelationshipElementID("trial", storage.EdgeID(c.Key)), "maxDepth": 1, "asOf": c.At}, 100)
		check(err)
		resp, err := svc.Search(ctx, "snapshot", nil, opts)
		check(err)
		if c.Payload == "" {
			if len(resp.Results) != 0 {
				t.Fatal("returned an out-of-window decision")
			}
			empty++
			continue
		}
		if len(resp.Results) != 1 || resp.Results[0].Relationship.Properties["payload"] != c.Payload {
			t.Fatalf("wrong as-of decision for %s at %s, hits %d", c.Key, c.At, len(resp.Results))
		}
		found++
	}
	require(len(keys) == 18 && found == 243 && empty == 36)
	t.Logf("reports=%d windows=%d rejected=%d reads=%d empty=%d", len(keys), windows, len(keys), found, empty)
}

type trialLinks struct {
	Scope string
	Links [][3]string
}
type frozen struct {
	Scope   string
	Answers []struct {
		Wide, Guided []string
		Before       int
	}
}
type follow struct{ Wide, Link, More, Deep, DeepLink []string }

func expand(g *graph, seeds []string) []string {
	var ids []string
	for _, s := range seeds {
		rows, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(s), Types: []string{"REVIEW"}, Direction: storage.AdjacentBoth})
		check(err)
		for _, e := range rows {
			next := e.EndNode
			if next == endpoint(s) {
				next = e.StartNode
			}
			id, ok := storage.ParseEdgeEndpointID(next)
			require(ok)
			ids = append(ids, string(id))
		}
	}
	sort.Strings(ids)
	return unique(seeds, ids)
}
func nextReads(in input, links trialLinks, prior frozen) []follow {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	// This retrieval-only projection deliberately leaves all accepted state alone.
	for i := range in.Reports {
		in.Reports[i].Fields = nil
	}
	g.ingest(in, nil)
	// Verify that array offsets used for rolling windows correspond exactly
	// to NEXT hops, including the terminal report. No event time is inferred.
	for i, r := range in.Reports {
		rows, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(r.ID), Types: []string{"NEXT"}, Direction: storage.AdjacentOutgoing})
		check(err)
		if i+1 == len(in.Reports) {
			require(len(rows) == 0)
			continue
		}
		require(len(rows) == 1 && rows[0].StartNode == endpoint(r.ID) && rows[0].EndNode == endpoint(in.Reports[i+1].ID))
	}
	for _, link := range links.Links {
		if link[2] == "candidate" {
			g.link(link[0], link[1], "REVIEW", props{"status": "possible"})
		}
	}
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	out := []follow{}
	for i, q := range in.Questions {
		old := prior.Answers[i]
		// Check the exact one-hop set against the independently frozen pairs.
		linked := expand(&g, old.Wide)
		want := slices.Clone(old.Wide)
		for _, l := range links.Links {
			if l[2] == "candidate" && (slices.Contains(old.Wide, l[0]) || slices.Contains(old.Wide, l[1])) {
				want = unique(want, l[:2])
			}
		}
		require(len(want) == len(linked))
		for _, id := range want {
			require(slices.Contains(linked, id))
		}
		opts := search.DefaultSearchOptions()
		opts.Relationships = true
		opts.Limit = 200
		opts.Types = []string{"REPORT"}
		resp, err := svc.Search(ctx, q.Text, nil, opts)
		check(err)
		var ids []string
		for _, r := range resp.Results {
			ids = append(ids, string(r.Relationship.ID))
		}
		deep := unique(old.Wide, ids)
		out = append(out, follow{old.Wide, linked, deep[:min(len(deep), len(linked))], deep, expand(&g, deep)})
	}
	return out
}
func TestMoreReads(t *testing.T) {
	dir := folder(t)
	links := readLines[trialLinks](dir, "links.jsonl")
	seeds := readLines[frozen](dir, "results.jsonl")
	require(len(links) == 100 && len(seeds) == len(links))
	out, err := os.OpenFile(filepath.Join(dir, "extra.jsonl"), os.O_EXCL|os.O_WRONLY|os.O_CREATE, 0600)
	check(err)
	defer out.Close()
	for j, l := range links {
		require(l.Scope == seeds[j].Scope)
		var in input
		readFixture(dir, filepath.Join("input", l.Scope+".json"), &in)
		require(in.Scope == l.Scope && len(in.Questions) == 20)
		check(json.NewEncoder(out).Encode(props{"scope": l.Scope, "answers": nextReads(in, l, seeds[j])}))
	}
	t.Log(fmt.Sprintf("%d scopes", len(links)))
}
