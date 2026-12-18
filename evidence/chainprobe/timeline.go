package main

import (
	"bytes"
	"context"
	_ "embed"
	"encoding/json"
	"fmt"
	"sort"
	"strconv"
	"strings"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

// Trusted changes use a separate input channel from extracted observations.
// A later effective change makes a slot. A correction replaces a claim in one slot.
type change struct {
	ID, Source, Subject, Field, Value, Revises string
	Since, Recorded                            int64
}

// Explicit epoch zero is valid. A missing or null time must never become epoch zero.
func (c *change) UnmarshalJSON(data []byte) error {
	type rawChange change
	raw := rawChange{Since: -1, Recorded: -1}
	dec := json.NewDecoder(bytes.NewReader(data))
	dec.DisallowUnknownFields()
	if err := dec.Decode(&raw); err != nil {
		return err
	}
	*c = change(raw)
	return nil
}

type track struct{ subject, field string }
type readTime struct {
	Subject, Field string
	Day, Known     int64
}
type timeline struct {
	scope string
	exec  *cypher.StorageExecutor
}

//go:embed state.cypher
var stateQuery string

func (t *timeline) at(ctx context.Context, q readTime) ([][]any, error) {
	if q.Subject == "" || q.Field == "" || q.Day < 0 || q.Known < 0 {
		return nil, fmt.Errorf("invalid read")
	}
	got, err := t.exec.Execute(ctx, stateQuery, map[string]any{"scope": t.scope, "subject": q.Subject, "field": q.Field, "day": q.Day, "known": q.Known})
	if err != nil {
		return nil, err
	}
	return got.Rows, nil
}

// A failed import discards the isolated graph. Only publish a fully checked batch.
func (g *graph) trusted(ctx context.Context, changes []change) (*timeline, error) {
	return g.epochs(ctx, changes, false)
}

// Reports are a separate projection. Civil days and conversation turns have
// different units. A turn must match the actual source observation.
func (g *graph) epochs(ctx context.Context, changes []change, reports bool) (*timeline, error) {
	seen := map[string]bool{}
	tracks := map[track]map[int64][]change{}
	for _, c := range changes {
		for _, s := range []string{c.ID, c.Source, c.Subject, c.Field, c.Value} {
			if strings.TrimSpace(s) == "" || s != strings.TrimSpace(s) {
				return nil, fmt.Errorf("invalid change")
			}
		}
		if c.Since < 0 || c.Recorded < 0 || (!reports && c.Recorded < c.Since) || seen[c.ID] {
			return nil, fmt.Errorf("bad time or duplicate claim")
		}
		r, err := g.read(ctx, c.Source)
		if err != nil {
			return nil, fmt.Errorf("unbound evidence: %w", err)
		}
		if reports && c.Recorded != int64(r.Turn) {
			return nil, fmt.Errorf("report turn mismatch")
		}
		seen[c.ID] = true
		k := track{c.Subject, c.Field}
		if tracks[k] == nil {
			tracks[k] = map[int64][]change{}
		}
		slots := tracks[k]
		slots[c.Since] = append(slots[c.Since], c)
	}
	// Slot identity follows the first claim, independent of ingestion order.
	for k, slots := range tracks {
		dates := make([]int64, 0, len(slots))
		for date := range slots {
			dates = append(dates, date)
		}
		sort.Slice(dates, func(i, j int) bool { return dates[i] < dates[j] })
		previous := ""
		for i, day := range dates {
			revs := slots[day]
			sort.Slice(revs, func(i, j int) bool { return revs[i].Recorded < revs[j].Recorded })
			slot := "s/" + revs[0].ID
			props := map[string]any{"subject": k.subject, "field": k.field, "since": day}
			if i+1 < len(dates) {
				props["until"] = dates[i+1]
			}
			g.node(slot, "Slot", props)
			g.link(previous, "PRECEDES", slot)
			previous = slot
			for j, c := range revs {
				if j == 0 && c.Revises != "" || j > 0 && (c.Revises != revs[j-1].ID || c.Recorded <= revs[j-1].Recorded) {
					return nil, fmt.Errorf("unknown, ambiguous or stale correction")
				}
				id := "v/" + c.ID
				props := map[string]any{"recorded": c.Recorded, "slot": slot, "value": c.Value}
				if j+1 < len(revs) {
					props["retired"] = revs[j+1].Recorded
				}
				g.node(id, "Claim", props)
				g.link(slot, "VERSION", id)
				g.link(id, "ASSERTED_IN", c.Source)
				if j > 0 {
					g.link(id, "SUPERSEDES", "v/"+c.Revises)
				}
			}
		}
	}
	if err := g.flush(ctx); err != nil {
		return nil, err
	}
	t := &timeline{scope: g.scope, exec: cypher.NewStorageExecutor(g.store)}
	for _, stmt := range []string{
		"CREATE CONSTRAINT slot_key FOR (s:Slot) REQUIRE s.key IS NODE KEY",
		"CREATE CONSTRAINT claim_key FOR (v:Claim) REQUIRE v.key IS NODE KEY",
		"CREATE CONSTRAINT slot_epoch FOR (s:Slot) REQUIRE temporal.epoch(s.since,s.until) GROUP BY s.scope,s.subject,s.field",
		"CREATE CONSTRAINT claim_epoch FOR (v:Claim) REQUIRE temporal.epoch(v.recorded,v.retired) GROUP BY v.slot",
		"CREATE INDEX slot_subject FOR (s:Slot) ON (s.scope,s.subject,s.field)",
	} {
		if _, err := t.exec.Execute(ctx, stmt, nil); err != nil {
			return nil, err
		}
	}
	return t, nil
}

// Read the stored edges back. Slot IDs identify their founding claim.
func (g *graph) clockLinks(ctx context.Context, changes []change) ([][3]string, error) {
	arcs := make([][3]string, 0)
	for _, c := range changes {
		prefix, kind := "s/", "PRECEDES"
		if c.Revises != "" {
			prefix, kind = "v/", "SUPERSEDES"
		}
		edges, err := g.adjacent(ctx, prefix+c.ID)
		if err != nil {
			return nil, err
		}
		if target := edges[kind]; target != "" {
			arcs = append(arcs, [3]string{kind, c.ID, strings.TrimPrefix(target, prefix)})
		}
	}
	return arcs, nil
}

// Entity lookup operates on the complete imported snapshot only. Historical
// reads continue to use stateQuery, never the final snapshot edges.
type entity struct {
	ID, Text string
	Vec      []float32
}
type lookup struct {
	Text string
	Vec  []float32
}
type selection struct {
	Hybrid         [][]any
	Lexical, Dense []string
	Paths          map[string]map[string][]string
}

//go:embed entity.cypher
var entityQuery string

// An observation can occur on multiple version paths. Follow only the current
// version at each slot and retain its source position.
func (g *graph) currentSource(ctx context.Context, slot string) (string, error) {
	edges, err := g.store.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: storage.NodeID(slot), Direction: storage.AdjacentBoth})
	if err != nil {
		return "", err
	}
	pos := ""
	for _, edge := range edges {
		if edge.Type != "VERSION" {
			continue
		}
		rel, err := g.adjacent(ctx, string(edge.EndNode))
		if err != nil {
			return "", err
		}
		if rel["<SUPERSEDES"] != "" {
			continue
		}
		if pos != "" || rel["ASSERTED_IN"] == "" {
			return "", fmt.Errorf("ambiguous current version")
		}
		pos = rel["ASSERTED_IN"]
	}
	if pos == "" {
		return "", fmt.Errorf("no current version")
	}
	return pos, nil
}

func (g *graph) entityPaths(ctx context.Context, key string) (map[string][]string, error) {
	edges, err := g.adjacent(ctx, "p/"+key)
	if err != nil {
		return nil, err
	}
	paths := map[string][]string{}
	for kind, id := range edges {
		field, ok := strings.CutPrefix(kind, "LATEST_")
		if !ok {
			continue
		}
		for id != "" && len(paths[field]) < 4 {
			pos, next := id, "<NEXT_OCCURRED"
			if field != "report" {
				pos, err = g.currentSource(ctx, id)
				if err != nil {
					return nil, err
				}
				next = "<PRECEDES"
			}
			paths[field] = append(paths[field], pos)
			adj, err := g.adjacent(ctx, id)
			if err != nil {
				return nil, err
			}
			id = adj[next]
		}
	}
	return paths, nil
}

func (g *graph) searchEntities(ctx context.Context, c corpus) ([]selection, error) {
	if len(c.Entities) == 0 || (len(c.Queries) == 0) != c.Rewalk || len(c.Changes) > 0 {
		return nil, fmt.Errorf("invalid entity batch")
	}
	dims := len(c.Entities[0].Vec)
	var svc *search.Service
	if !c.Rewalk {
		svc = search.NewService(g.store, dims, nil)
		defer svc.Close()
	}
	heads := map[string]string{}
	members := map[string]string{}
	for _, m := range c.Messages {
		for _, e := range m.Events {
			if e.Occurred == "" {
				return nil, fmt.Errorf("missing occurrence key")
			}
			id := "e" + strconv.Itoa(m.Turn) + "." + strconv.Itoa(e.Offset)
			heads[e.Occurred] = id
			members[id] = e.Occurred
		}
	}
	known := map[string]bool{}
	for _, item := range c.Entities {
		if item.ID == "" || known[item.ID] || heads[item.ID] == "" || !c.Rewalk && (dims == 0 || len(item.Vec) != dims || item.Text == "") {
			return nil, fmt.Errorf("invalid entity")
		}
		known[item.ID] = true
		id := "p/" + item.ID
		g.node(id, "Entity", map[string]any{"content": item.Text})
		if !c.Rewalk {
			node := g.nodes[len(g.nodes)-1]
			node.ChunkEmbeddings = [][]float32{item.Vec}
			if err := svc.IndexNode(node); err != nil {
				return nil, err
			}
		}
		g.link(id, "LATEST_report", heads[item.ID])
	}
	if len(known) != len(heads) {
		return nil, fmt.Errorf("missing entity")
	}
	latest := map[track]change{}
	for _, r := range c.Reports {
		if !known[r.Subject] || members[r.Source] != r.Subject || r.Field == "report" {
			return nil, fmt.Errorf("invalid participant binding")
		}
		k := track{r.Subject, r.Field}
		if old, ok := latest[k]; r.Revises == "" && (!ok || r.Since > old.Since) {
			latest[k] = r
		}
	}
	if err := g.flush(ctx); err != nil {
		return nil, err
	}
	executor := cypher.NewStorageExecutor(g.store)
	if len(c.Reports) > 0 {
		t, err := g.epochs(ctx, c.Reports, true)
		if err != nil {
			return nil, err
		}
		executor = t.exec
		for k, r := range latest {
			g.link("p/"+k.subject, "LATEST_"+k.field, "s/"+r.ID)
		}
		if err := g.flush(ctx); err != nil {
			return nil, err
		}
	}
	// Rebuild identity partitions independently of ranking. The caller reuses
	// the frozen shortlist and selects the partition of each original head.
	if c.Rewalk {
		result := selection{Paths: map[string]map[string][]string{}}
		for key := range known {
			path, err := g.entityPaths(ctx, key)
			if err != nil {
				return nil, err
			}
			result.Paths[key] = path
		}
		return []selection{result}, nil
	}
	executor.SetSearchService(svc)
	results := make([]selection, 0, len(c.Queries))
	for _, q := range c.Queries {
		if q.Text == "" || len(q.Vec) != dims {
			return nil, fmt.Errorf("invalid query")
		}
		rows, err := executor.Execute(ctx, entityQuery, map[string]any{"query": q.Text, "embedding": q.Vec, "scope": c.Scope})
		if err != nil {
			return nil, err
		}
		result := selection{Hybrid: rows.Rows, Paths: map[string]map[string][]string{}}
		keys := map[string]bool{}
		for _, row := range result.Hybrid {
			id, ok := row[0].(string)
			if !ok || row[5] != false {
				return nil, fmt.Errorf("invalid hybrid result %v", row)
			}
			row[0] = strings.TrimPrefix(id, "p/")
			keys[row[0].(string)] = true
		}
		for _, dense := range []bool{false, true} {
			opts := search.DefaultSearchOptions()
			floor := 0.0
			opts.MinSimilarity = &floor
			opts.Types = []string{"Entity"}
			opts.Limit = 24
			text, vec, ids := q.Text, []float32(nil), &result.Lexical
			if dense {
				text, vec, ids = "", q.Vec, &result.Dense
			}
			resp, err := svc.Search(ctx, text, vec, opts)
			if err != nil {
				return nil, err
			}
			for _, r := range resp.Results {
				key := strings.TrimPrefix(r.ID, "p/")
				keys[key] = true
				*ids = append(*ids, key)
			}
		}
		for key := range keys {
			if !known[key] {
				return nil, fmt.Errorf("unknown entity %q", key)
			}
			path, err := g.entityPaths(ctx, key)
			if err != nil {
				return nil, err
			}
			result.Paths[key] = path
		}
		results = append(results, result)
	}
	return results, nil
}
