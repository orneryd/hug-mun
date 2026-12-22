//go:build storykeys

package storykeys

import (
	"encoding/json"
	"errors"
	"fmt"
	lc "github.com/orneryd/nornicdb/pkg/storage/logicalcursor"
	"os"
	"path/filepath"
	"slices"
	"testing"
)

const base = `MATCH (a:Topic)-[r:REPORT]->(m:Passage) WHERE r.recorded <= $cutoff`
const columns = ` RETURN r.cid AS id, r.recorded AS recorded, r.stamp AS stamp, r.content AS body`
const links = `MATCH ()-[a:REPORT]->()
MATCH EDGE(a)-[x:REFERS_TO]->EDGE(b)
RETURN a.cid AS origin,x.kind AS kind,b.cid AS target`

func (g *graph) selectClaims(q query, drop string) []report {
	p := props{"cutoff": q.Cutoff}
	if drop == "cutoff" {
		p["cutoff"] = int64(999)
	}
	stmt := base
	if drop != "entity" {
		stmt += " AND a.key = $entity"
		p["entity"] = q.Entity
	}
	if q.Event != "*" && drop != "event" {
		stmt += " AND r.event = $event"
		p["event"] = q.Event
	}
	if q.Role != "*" && drop != "role" {
		stmt += " AND r.role = $role"
		p["role"] = q.Role
	}
	if q.Lo > 0 && drop != "window" {
		stmt += " AND r.stamp >= $lo AND r.stamp < $hi"
		p["lo"], p["hi"] = q.Lo, q.Hi
	}
	stmt += columns + " ORDER BY "
	if q.Order == "event" && drop != "order" {
		stmt += "stamp, "
	}
	stmt += "recorded, id"
	var out []report
	for _, row := range g.run(stmt, p) {
		var v report
		must(json.Unmarshal([]byte(row[3].(string)), &v))
		if row[0] != v.Claim.ID || row[1] != v.Passage.Tick || row[2] != stamp(v.Claim) {
			panic("changed projection")
		}
		out = append(out, v)
	}
	return out
}
func ids(rs []report) []string {
	var out []string
	for _, r := range rs {
		out = append(out, r.Claim.ID)
	}
	return out
}
func filter(q query, all []report) []report {
	var out []report
	for _, r := range all {
		m := r.Claim
		if m.Entity != q.Entity || r.Passage.Tick > q.Cutoff {
			panic("leak")
		}
		if m.Event != q.Event && q.Event != "*" || m.Role != q.Role && q.Role != "*" {
			continue
		}
		if q.Lo != 0 && (stamp(m) < q.Lo || stamp(m) >= q.Hi) {
			continue
		}
		out = append(out, r)
	}
	if q.Order == "event" {
		slices.SortStableFunc(out, func(a, b report) int { return int(stamp(a.Claim) - stamp(b.Claim)) })
	}
	return out
}
func save(dir, name string, v any) {
	must(os.WriteFile(filepath.Join(dir, name), []byte(encode(v)+"\n"), 0600))
}
func TestStory(t *testing.T) {
	dir := os.Getenv("STORY_DIR")
	if dir == "" {
		t.Skip("requires private source export")
	}
	for _, name := range []string{"100K-03", "100K-15", "fiction"} {
		t.Run(name, func(t *testing.T) {
			rows := sources(dir, name)
			rs, e := bind(rows, annotations(name))
			must(e)
			g := build(t, dir, name, rows, rs)
			expected := map[string]string{}
			for _, r := range rs {
				if r.Claim.Link != "" {
					expected[r.Claim.ID] = r.Claim.Link + "/" + r.Claim.Target
				}
			}
			for _, row := range g.run(links, nil) {
				id := row[0].(string)
				if expected[id] != fmt.Sprint(row[1], "/", row[2]) {
					t.Fatal("incorrect reference", row)
				}
				delete(expected, id)
			}
			if len(expected) > 0 {
				t.Fatal("missing links", expected)
			}
			output := map[string]map[string][]string{}
			for _, q := range requests(name) {
				all := read(g.open(q.Entity, q.Cutoff), g.ctx)
				g.attach(all, q.Cutoff)
				for _, r := range all {
					if r.Reply != nil && r.Reply.Tick > q.Cutoff {
						t.Fatal(q.Name, "returned later reply", r.Reply.Key)
					}
				}
				for _, r := range all {
					if name != "fiction" && r.Passage.Tick < q.Cutoff && r.Reply == nil {
						t.Fatal(q.Name, "missing eligible reply")
					}
				}
				want := filter(q, all)
				save(dir, name+"."+q.Name+".rows", describe(q, g.streams[q.Entity].scope.Revision, want, all))
				res := map[string][]string{"cursor": ids(want)}
				for _, drop := range []string{"none", "entity", "event", "role", "cutoff", "window", "order"} {
					got := g.selectClaims(q, drop)
					if drop == "none" {
						g.attach(got, q.Cutoff)
					}
					if drop == "none" && encode(got) != encode(want) {
						t.Fatalf("%s disagrees: %v vs %v", q.Name, ids(got), ids(want))
					}
					res[drop] = ids(got)
				}
				output[q.Name] = res
			}
			save(dir, name+".answers", output)
			save(dir, name+".admitted", rs)
			g.retrieval(t, dir, name, rows, rs)
			for key, s := range g.streams {
				c := g.open(key, 999)
				must(g.db.DeleteEdge(g.ctx, s.links[0].ID))
				broken := g.open(key, 999)
				state, err := broken.Check(g.ctx)
				broken.Close()
				if !errors.Is(err, lc.ErrIncomplete) || state != lc.Incomplete {
					t.Fatal("silent omission")
				}
				if len(read(c, g.ctx)) != len(s.links)-1 {
					t.Fatal("unstable snapshot")
				}
			}
			t.Log(name, len(rows), "messages", len(rs), "marks", len(g.streams), "verified streams", len(output), "queries")
		})
	}
}
func TestReject(t *testing.T) {
	r := passage{Key: "p", Text: "a b b"}
	m := mark{ID: "x", Source: "p", Entity: "one", Event: "ev", Role: "planned", Precision: "unknown", Anchor: "a"}
	for _, k := range []string{"source", "entity", "event", "role", "anchor", "target", "duplicate"} {
		v := m
		switch k {
		case "source":
			v.Source = "other"
		case "entity":
			v.Entity = ""
		case "event":
			v.Event = ""
		case "role":
			v.Role = ""
		case "anchor":
			v.Anchor = "b"
		case "target":
			v.Target = "z"
			v.Link = "related"
		}
		ms := []mark{v}
		if k == "duplicate" {
			ms = append(ms, v)
		}
		if _, err := bind([]passage{r}, ms); err == nil {
			t.Fatal(k)
		}
	}
}
