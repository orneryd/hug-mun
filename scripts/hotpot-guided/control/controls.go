package main

import (
	"errors"
	"fmt"
	"slices"
	"time"

	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

func ensure(ok bool, name string) {
	if !ok {
		panic(name)
	}
	fmt.Println("PASS", name)
}
func controls() {
	g0, e := storage.NewBadgerEngineInMemory()
	check(e)
	defer g0.Close()
	check(g0.GetSchemaForNamespace(db).AddConstraint(storage.Constraint{Name: "windows", Type: storage.ConstraintTemporal, EntityType: storage.ConstraintEntityRelationship, Label: "LINKS_TO", Properties: []string{"key", "lo", "hi"}}))
	g := storage.NewNamespacedEngine(g0, db)
	svc := search.NewService(g, 384, nil)
	defer svc.Close()
	vec := make([]float32, 384)
	vec[0] = 1
	features := map[ID]feature{}
	for _, id := range []ID{"start", "bridge", "alternate", "answer", "secret", "other", "hub", "irrelevant", "inactive"} {
		label := "Page"
		if id == "secret" {
			label = "Private"
		}
		n := &storage.Node{ID: id, Labels: []string{label}, Properties: props{"content": "bike repair"}, ChunkEmbeddings: [][]float32{vec}}
		put(g, n)
		check(svc.IndexNode(n))
		features[id] = feature{"bike repair", vec, vec}
	}
	add := func(id string, a, b ID, k string, l, h int) { check(link(g, id, a, b, k, l, h, id)) }
	add("one", "start", "bridge", "LINKS_TO", 1, 7)
	add("two", "bridge", "answer", "LINKS_TO", 2, 4)
	err := link(g, "overlap", "bridge", "other", "LINKS_TO", 3, 5, "two")
	var violation *storage.ConstraintViolationError
	ensure(errors.As(err, &violation) && violation.Type == storage.ConstraintTemporal, fmt.Sprint("overlap rejected by temporal constraint ", err))
	check(link(g, "successor", "bridge", "other", "LINKS_TO", 4, 7, "two"))
	add("wrongKind", "bridge", "answer", "OTHER", 0, 9)
	add("late", "start", "alternate", "LINKS_TO", 5, 8)
	add("independent", "alternate", "answer", "LINKS_TO", 0, 9)
	add("secretFirst", "start", "secret", "LINKS_TO", 0, 9)
	add("secretLast", "bridge", "secret", "LINKS_TO", 0, 9)
	add("staffFirst", "start", "inactive", "STAFF", 0, 9)
	add("staffLast", "bridge", "answer", "STAFF", 0, 9)
	add("h", "start", "hub", "LINKS_TO", 0, 9)
	for i := 0; i < 48; i++ {
		id := ID(fmt.Sprintf("decoy%02d", i))
		put(g, &storage.Node{ID: id, Labels: []string{"Page"}})
		add("d"+string(id), "hub", id, "LINKS_TO", 0, 9)
	}
	r := caller("reader", g, svc)
	r.features = features
	txt := caller("text", g, svc)
	txt.features = features
	_, err = admit(nil, g, svc)
	ensure(err != nil, "no principal rejected")
	_, err = admit(principal("unassigned"), g, svc)
	ensure(err != nil, "no database access rejected")
	res := r.rank("bike repair", vec)
	ensure(res.Voted == 8 && len(res.Base) == 8 && !slices.Contains(res.Base, ID("secret")) && res.Dense > 0 && res.BM > 0, "projected hybrid candidates exclude hidden page")
	t := txt.rank("bike repair", vec)
	ensure(t.Voted == 0 && t.Dense == 0 && t.BM > 0, "text-only caller gets no vector votes")
	p := positions([]ID{"secret", "answer", "other", "bridge", "alternate", "hub"})
	typ := [2][]string{{"LINKS_TO"}, {"LINKS_TO"}}
	run := func(n int) walk { return r.walk("start", stamp(n), typ, p, 8) }
	reachable := func(w walk, x ID) bool {
		for _, ends := range w.Via {
			if slices.Contains(ends, x) {
				return true
			}
		}
		return false
	}
	ensure(!reachable(run(0), "answer"), "first hop in future")
	ensure(!reachable(run(1), "answer"), "second hop in future and unrelated relation ignored")
	ensure(run(2).Best == (pair{"bridge", "answer"}), "inclusive start, useful path above a hub")
	ensure(len(run(2).Via["hub"]) == 32, "high-degree branch capped")
	ensure(!reachable(run(4), "answer") && run(4).Best.End == "other", "exclusive end and same-key successor")
	ensure(run(5).Best == (pair{"alternate", "answer"}), "independent route survives expiry")
	ensure(!reachable(run(8), "answer"), "first hop expired despite valid second edge")
	ensure(!reachable(run(3), "secret") && !slices.Contains(run(3).First, ID("secret")), "node permission enforced on both hops")
	ensure(len(r.walk("secret", stamp(3), typ, p, 8).First) == 0, "hidden start withheld")
	ensure(len(caller("blind", g, svc).walk("start", stamp(3), typ, p, 8).First) == 0, "unreadable end cannot become open interval")
	both := [2][]string{{"LINKS_TO", "STAFF"}, {"LINKS_TO", "STAFF"}}
	staff := caller("staff", g, svc)
	a, b := r.walk("start", stamp(4), both, p, 8), staff.walk("start", stamp(4), both, p, 8)
	ensure(!slices.Contains(a.First, ID("inactive")) && slices.Contains(b.First, ID("inactive")), "relationship permissions at first hop")
	ensure(!reachable(a, "answer") && reachable(b, "answer"), "relationship permissions at second hop")
	ensure(!active(props{"lo": stamp(3), "hi": stamp(3)}, stamp(3)) && !active(props{"lo": stamp(1)}, stamp(3)) && !active(props{"lo": "unknown", "hi": stamp(9)}, stamp(3)), "invalid, partial or empty windows fail closed")
	ensure(active(props{"lo": stamp(1), "hi": stamp(2)}, stamp(2).Add(-time.Nanosecond)), "last included nanosecond")
}

type obs struct {
	ID              string
	Received, Final int
	Unknown         bool
	Tags            []string
	Windows         []struct {
		Entity string
		Lo, Hi int
	}
}

func police() {
	var inputs []obs
	read("police.json", &inputs)
	raw := storage.NewMemoryEngine()
	defer raw.Close()
	g := storage.NewNamespacedEngine(raw, db)
	add := func(id ID) { put(g, &storage.Node{ID: id, Labels: []string{"Page"}}) }
	seen := map[ID]bool{}
	for _, o := range inputs {
		add(ID(o.ID))
		for i, x := range o.Tags {
			via := ID(o.ID + "-" + x)
			add(via)
			if !seen[ID(x)] {
				add(ID(x))
				seen[ID(x)] = true
			}
			check(link(g, fmt.Sprintf("match%s-%d", o.ID, i), ID(o.ID), via, "TRACK", o.Received, o.Final+1, ""))
		}
		for i, w := range o.Windows {
			check(link(g, fmt.Sprintf("fit%s-%d", o.ID, i), ID(o.ID+"-"+w.Entity), ID(w.Entity), "FITS", w.Lo, w.Hi, ""))
		}
	}
	s := caller("reader", g, nil)
	enc, done := out("police.jsonl")
	defer done()
	for _, o := range inputs {
		for _, cut := range []int{o.Received, o.Final} {
			w := s.walk(ID(o.ID), stamp(cut), [2][]string{{"TRACK"}, {"FITS"}}, order{}, 8)
			ids := []ID{}
			for _, v := range w.Via {
				ids = append(ids, v...)
			}
			slices.Sort(ids)
			check(enc.Encode(props{"report": o.ID, "at": cut, "candidates": ids, "unknown": o.Unknown}))
		}
	}
}
