// Command chainprobe builds a fresh single-scope graph before accepting seed IDs.
// Input is one JSON corpus followed by lists of event IDs, one request per line.
// A seed "e12.4" refers to offset 4 of report 12 in this isolated store.
package main

import (
	"bufio"
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"slices"
	"strconv"
	"strings"
	"time"

	"github.com/orneryd/nornicdb/pkg/storage"
)

type mention struct {
	Occurred, Relation                                 string
	Offset, Stop                                       int
	Quote, Actor, Action, Target, Mode, Numbers, Topic string
}
type message struct {
	Turn   int
	Events []mention
}
type corpus struct {
	Scope    string
	Messages []message
	Changes  []change
	Reports  []change
	Entities []entity
	Queries  []lookup
	Rewalk   bool
}
type graph struct {
	store  storage.Engine
	scope  string
	nodes  []*storage.Node
	edges  []*storage.Edge
	counts map[string]int
	stamp  time.Time
}
type row struct {
	OccurredBefore                 string `json:",omitempty"`
	OccurredAfter                  string `json:",omitempty"`
	From                           string `json:",omitempty"`
	To                             string `json:",omitempty"`
	ID                             string
	Turn, Offset                   int
	Quote                          string
	Next, Previous, Earlier, Later string
}

func (g *graph) node(id, label string, props map[string]any) {
	props["scope"] = g.scope
	props["key"] = id
	g.nodes = append(g.nodes, &storage.Node{ID: storage.NodeID(id), Labels: []string{label}, Properties: props, CreatedAt: g.stamp, UpdatedAt: g.stamp})
	g.counts[label]++
}
func (g *graph) link(a, kind, b string) {
	if a == "" {
		return
	}
	g.edges = append(g.edges, &storage.Edge{ID: storage.EdgeID(kind + "." + strconv.Itoa(len(a)) + "." + a + b), Type: kind, StartNode: storage.NodeID(a), EndNode: storage.NodeID(b), CreatedAt: g.stamp})
	g.counts[kind]++
}
func (g *graph) flush(ctx context.Context) error {
	for len(g.nodes) > 0 {
		n := min(512, len(g.nodes))
		if err := g.store.BulkCreateNodes(ctx, g.nodes[:n]); err != nil {
			return err
		}
		g.nodes = g.nodes[n:]
	}
	for len(g.edges) > 0 {
		n := min(512, len(g.edges))
		if err := g.store.BulkCreateEdges(ctx, g.edges[:n]); err != nil {
			return err
		}
		g.edges = g.edges[n:]
	}
	return nil
}
func ingest(ctx context.Context, s storage.Engine, c corpus) (*graph, error) {
	if strings.TrimSpace(c.Scope) == "" || len(c.Messages) == 0 {
		return nil, fmt.Errorf("empty scope or stream")
	}
	g := &graph{store: s, scope: c.Scope, counts: map[string]int{}, stamp: time.Now()}
	topics := map[string]string{}
	occurrences := map[string]string{}
	lastTurn := 0
	prior := ""
	for _, m := range c.Messages {
		if m.Turn <= lastTurn {
			return nil, fmt.Errorf("unordered or duplicate report")
		}
		turn := strconv.Itoa(m.Turn)
		mid := "m" + turn
		g.node(mid, "Message", map[string]any{"turn": int64(m.Turn)})
		g.link(prior, "NEXT_REPORT", mid)
		prior, lastTurn = mid, m.Turn
		prev, priorEvent, end := "", "", 0
		for _, e := range m.Events {
			if e.Offset < end || e.Stop <= e.Offset || strings.TrimSpace(e.Quote) == "" || len([]rune(e.Quote)) != e.Stop-e.Offset {
				return nil, fmt.Errorf("invalid or overlapping span in %s", mid)
			}
			k := turn + "." + strconv.Itoa(e.Offset)
			cid, eid := "c"+k, "e"+k
			g.node(cid, "Clause", map[string]any{"quote": e.Quote, "turn": int64(m.Turn), "offset": int64(e.Offset), "stop": int64(e.Stop)})
			g.node(eid, "Observation", map[string]any{"actor": e.Actor, "action": e.Action, "target": e.Target, "mode": e.Mode, "numbers": e.Numbers, "topic": e.Topic})
			g.link(eid, "SUPPORTED_BY", cid)
			g.link(cid, "PART_OF", mid)
			g.link(prev, "NEXT", cid)
			if e.Relation != "" {
				// The input encodes a canonical set. Store each type as its own edge.
				last := ""
				for kind := range strings.SplitSeq(e.Relation, "|") {
					if priorEvent == "" || !eventRelation(kind) || kind <= last {
						return nil, fmt.Errorf("invalid event relation at %s", eid)
					}
					g.link(priorEvent, kind, eid)
					last = kind
				}
			}
			if e.Occurred != "" {
				g.link(occurrences[e.Occurred], "NEXT_OCCURRED", eid)
				occurrences[e.Occurred] = eid
			}
			prev, priorEvent, end = cid, eid, e.Stop
			if e.Topic != "" {
				g.link(topics[e.Topic], "NEXT_MENTION", eid)
				topics[e.Topic] = eid
			}
		}
		if len(g.nodes) >= 1024 {
			if err := g.flush(ctx); err != nil {
				return nil, err
			}
		}
	}
	if err := g.flush(ctx); err != nil {
		return nil, err
	}
	total, err := s.NodeCount(ctx)
	if err != nil || int(total) != g.counts["Message"]+2*g.counts["Clause"] {
		return nil, fmt.Errorf("node count %d: %v", total, err)
	}
	for _, kind := range []string{"SUPPORTED_BY", "PART_OF", "NEXT", "NEXT_MENTION", "NEXT_REPORT", "NEXT_OCCURRED", "CO_MORBID", "PRECEDES", "CAUSED", "RESULTED_IN", "ATTEMPTED"} {
		n, err := s.EdgeCountByType(ctx, kind)
		if err != nil || int(n) != g.counts[kind] {
			return nil, fmt.Errorf("%s count %d: %v", kind, n, err)
		}
	}
	return g, nil
}
func (g *graph) adjacent(ctx context.Context, id string) (map[string]string, error) {
	edges, err := g.store.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: storage.NodeID(id), Direction: storage.AdjacentBoth})
	if err != nil {
		return nil, err
	}
	result := map[string]string{}
	for _, e := range edges {
		key, value := e.Type, string(e.EndNode)
		if value == id {
			key, value = "<"+key, string(e.StartNode)
		}
		if key == "<ASSERTED_IN" || key == "VERSION" {
			continue
		}
		if value == id || result[key] != "" {
			return nil, fmt.Errorf("loop or fork at %s", id)
		}
		result[key] = value
	}
	return result, nil
}

// eventRelation restricts optional suggestions to neighboring observations.
func eventRelation(kind string) bool {
	return kind == "ATTEMPTED" || kind == "RESULTED_IN" || kind == "CAUSED" || kind == "CO_MORBID" || kind == "PRECEDES"
}

func (g *graph) read(ctx context.Context, id string) (row, error) {
	var r row
	if !strings.HasPrefix(id, "e") {
		return r, fmt.Errorf("bad seed")
	}
	e, err := g.adjacent(ctx, id)
	if err != nil {
		return r, err
	}
	cid := e["SUPPORTED_BY"]
	if cid == "" {
		return r, fmt.Errorf("missing support for %s", id)
	}
	links, err := g.adjacent(ctx, cid)
	if err != nil {
		return r, err
	}
	c, err := g.store.GetNode(ctx, storage.NodeID(cid))
	if err != nil {
		return r, err
	}
	if c.Properties["scope"] != g.scope || links["<SUPPORTED_BY"] != id {
		return r, fmt.Errorf("invalid provenance")
	}
	turn := int(c.Properties["turn"].(int64))
	if links["PART_OF"] != "m"+strconv.Itoa(turn) {
		return r, fmt.Errorf("wrong source")
	}
	r = row{ID: id, Turn: turn, Offset: int(c.Properties["offset"].(int64)), Quote: c.Properties["quote"].(string), Earlier: e["<NEXT_MENTION"], Later: e["NEXT_MENTION"]}
	for kind, field := range map[string]*string{"<NEXT": &r.Previous, "NEXT": &r.Next} {
		if near := links[kind]; near != "" {
			back, err := g.adjacent(ctx, near)
			if err != nil {
				return r, err
			}
			if back["PART_OF"] != links["PART_OF"] || back["<SUPPORTED_BY"] == "" {
				return r, fmt.Errorf("neighbor outside report")
			}
			*field = back["<SUPPORTED_BY"]
		}
	}
	r.OccurredBefore, r.OccurredAfter = e["<NEXT_OCCURRED"], e["NEXT_OCCURRED"]
	var incoming, outgoing []string
	for raw, peer := range e {
		kind := strings.TrimPrefix(raw, "<")
		if !eventRelation(kind) {
			continue
		}
		want, target := r.Next, &outgoing
		if kind != raw {
			want, target = r.Previous, &incoming
		}
		if peer != want {
			return r, fmt.Errorf("invalid event adjacency at %s", id)
		}
		*target = append(*target, kind)
	}
	slices.Sort(incoming)
	slices.Sort(outgoing)
	r.From, r.To = strings.Join(incoming, "|"), strings.Join(outgoing, "|")
	return r, nil
}
func run(ctx context.Context, in io.Reader, out io.Writer) error {
	dec := json.NewDecoder(bufio.NewReader(in))
	dec.DisallowUnknownFields()
	enc := json.NewEncoder(out)
	var data corpus
	if err := dec.Decode(&data); err != nil {
		return err
	}
	mem := storage.NewMemoryEngine()
	defer mem.Close()
	s := storage.NewNamespacedEngine(mem, "chain")
	g, err := ingest(ctx, s, data)
	if err != nil {
		return err
	}
	if data.Rewalk || len(data.Entities) > 0 || len(data.Queries) > 0 {
		hits, err := g.searchEntities(ctx, data)
		if err != nil {
			return err
		}
		return enc.Encode(hits)
	}
	var history *timeline
	var result any = g.counts
	if len(data.Reports) > 0 {
		if len(data.Changes) > 0 {
			return fmt.Errorf("mixed epoch units")
		}
		history, err = g.epochs(ctx, data.Reports, true)
		if err != nil {
			return err
		}
		links, err := g.clockLinks(ctx, data.Reports)
		if err != nil {
			return err
		}
		result = map[string]any{"counts": g.counts, "arcs": links}
	} else if len(data.Changes) > 0 {
		history, err = g.trusted(ctx, data.Changes)
		if err != nil {
			return err
		}
	}
	data = corpus{}
	if err := enc.Encode(result); err != nil {
		return err
	}
	for {
		var raw json.RawMessage
		if err := dec.Decode(&raw); err == io.EOF {
			return nil
		} else if err != nil {
			return err
		}
		if len(raw) > 0 && raw[0] == '{' {
			if history == nil {
				return fmt.Errorf("no verified history")
			}
			var req readTime
			req.Day, req.Known = -1, -1
			request := json.NewDecoder(bytes.NewReader(raw))
			request.DisallowUnknownFields()
			if err := request.Decode(&req); err != nil {
				return err
			}
			rows, err := history.at(ctx, req)
			if err != nil {
				return err
			}
			if err := enc.Encode(rows); err != nil {
				return err
			}
			continue
		}
		var ids []string
		if err := json.Unmarshal(raw, &ids); err != nil {
			return err
		}
		if ids == nil {
			return fmt.Errorf("expected seed list")
		}
		result := map[string]row{}
		for _, id := range ids {
			rec, err := g.read(ctx, id)
			if err != nil {
				return err
			}
			result[id] = rec
		}
		if err := enc.Encode(result); err != nil {
			return err
		}
	}
}
func main() {
	if err := run(context.Background(), os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
