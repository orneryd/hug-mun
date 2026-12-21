package main

import (
	"cmp"
	"encoding/json"
	"os"
	"path/filepath"
	"slices"
	"testing"
	"time"

	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

// One provisional mention per predicate. The document address and offsets are
// stable across replays. Start/end count Unicode code points in the report.
func attach(g *graph, r report, spans [][]any) {
	length := len([]rune(r.Text))
	for j, s := range spans {
		require(len(s) == 8)
		low, high, left, right := int(s[0].(float64)), int(s[1].(float64)), int(s[2].(float64)), int(s[3].(float64))
		require(0 <= low && low <= left && left < right && right <= high && high <= length)
		n := storage.NodeID(r.ID)
		id := g.id()
		g.add(edge(id, n, n, "ACTION_MENTION", props{"lo": low, "hi": high, "start": left, "end": right, "lemma": s[4], "subject": s[5], "object": s[6], "cues": s[7], "status": "provisional"}))
		g.link(r.ID, id, "DESCRIBES", props{"ordinal": j})
	}
}

func mentions(g *graph, source string) [][]any {
	es, err := g.g.ReadAdjacentEdges(ctx, storage.AdjacentEdgeRead{Node: endpoint(source), Types: []string{"DESCRIBES"}, Direction: storage.AdjacentOutgoing})
	check(err)
	rows := make([][]any, len(es))
	for _, m := range es {
		id, ok := storage.ParseEdgeEndpointID(m.EndNode)
		require(ok && m.StartNode == endpoint(source))
		a, err := g.g.GetEdge(ctx, id)
		check(err)
		p := a.Properties
		require(a.Type == "ACTION_MENTION" && p["status"] == "provisional" && a.StartNode == storage.NodeID(source))
		j := m.Properties["ordinal"].(int64)
		require(rows[j] == nil)
		rows[j] = []any{p["lo"], p["hi"], p["start"], p["end"], p["lemma"], p["subject"], p["object"], p["cues"]}
	}
	return rows
}

func indexMentions(in input, spans map[string][][]any) (props, int, int) {
	db := storage.NewMemoryEngine()
	defer db.Close()
	g := graph{g: storage.NewNamespacedEngine(db, "trial")}
	c := g.ingest(in, func(_, _, _, _ string) string { return "possible revision" })
	require(c["overlap"] == 0 && len(spans) == len(in.Reports))
	count := 0
	for _, r := range in.Reports {
		v, ok := spans[r.ID]
		require(ok)
		attach(&g, r, v)
		count += len(v)
	}
	svc := search.NewService(g.g, 2, nil)
	defer svc.Close()
	svc.SetRelationshipFulltextProperties([]string{"content"})
	svc.EnableRelationshipSearch(nil)
	svc.StartRelationshipIndex()
	var answers []props
	for _, q := range in.Questions {
		answers = append(answers, g.answer(svc, q))
	}
	read := map[string][][]any{}
	for _, r := range in.Reports {
		read[r.ID] = mentions(&g, r.ID)
	}
	want, err := json.Marshal(spans)
	check(err)
	got, err := json.Marshal(read)
	check(err)
	require(slices.Equal(want, got))
	return props{"scope": in.Scope, "spans": read, "answers": answers}, c["cardinality"].(int), count
}

func TestActionGraph(t *testing.T) {
	reports := []report{{ID: "u1", Text: "Éva left."}, {ID: "u3", Text: "Why?"}}
	m := []any{0., 8., 4., 8., "leave", []any{0., 3.}, []any{}, []any{}}
	result, holds, n := indexMentions(input{Scope: "check", Reports: reports}, map[string][][]any{"u1": {m}, "u3": {}})
	rows := result["spans"].(map[string][][]any)
	require(holds == 0 && n == 1 && len(rows["u3"]) == 0 && rows["u1"][0][4] == "leave")
}

func TestAllActionGraphs(t *testing.T) {
	dir := folder(t)
	paths, err := filepath.Glob(filepath.Join(dir, "input", "*.json"))
	check(err)
	require(len(paths) == 100)
	sizes := map[string]int64{}
	for _, path := range paths {
		info, err := os.Stat(path)
		check(err)
		sizes[path] = info.Size()
	}
	slices.SortStableFunc(paths, func(a, b string) int { return cmp.Compare(sizes[b], sizes[a]) })
	deadline := time.Now().Add(10 * time.Minute)
	f, err := os.OpenFile(filepath.Join(dir, "actions.jsonl"), os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
	check(err)
	defer f.Close()
	holds, count, total := 0, 0, 0
	for _, p := range paths {
		name := filepath.Base(p)
		var in input
		var spans map[string][][]any
		readFixture(dir, "input/"+name, &in)
		// extract.py publishes each file by rename. Large conversations can
		// enter the graph while smaller ones are still being parsed.
		for os.Getenv("STREAM_ACTIONS") == "1" && time.Now().Before(deadline) {
			if _, e := os.Stat(filepath.Join(dir, "parsed", name)); !os.IsNotExist(e) {
				break
			}
			time.Sleep(time.Second)
		}
		readFixture(dir, "parsed/"+name, &spans)
		result, h, n := indexMentions(in, spans)
		holds += h
		count += n
		total += len(in.Reports)
		check(json.NewEncoder(f).Encode(result))
		t.Log(in.Scope, n)
	}
	require(holds == 57 && total == 163559)
	t.Logf("reports=%d holds=%d actions=%d", total, holds, count)
}
