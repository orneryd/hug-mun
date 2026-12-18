package main

import (
	"bytes"
	"context"
	_ "embed"
	"encoding/json"
	"fmt"
	"sort"
	"strings"

	"github.com/orneryd/nornicdb/pkg/cypher"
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
