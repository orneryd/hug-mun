// Load the actual shared object and execute requests against disposable NornicDB instances.
package main

import (
	"bufio"
	"context"
	_ "embed"
	"encoding/json"
	"fmt"
	"os"
	"reflect"
	"runtime"
	"sort"
	"strings"
	"time"

	"github.com/orneryd/nornicdb/pkg/auth"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"github.com/orneryd/nornicdb/pkg/nornicdb"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type props = map[string]any
type local struct {
	h.DatabaseRouter
	db    *nornicdb.DB
	reads int
}

func (*local) DefaultDatabaseName() string              { return "nornic" }
func (*local) ResolveDatabase(s string) (string, error) { return s, nil }
func (d *local) Query(ctx context.Context, name, stmt string, args props) ([]props, error) {
	if name != "nornic" {
		panic("wrong database")
	}
	d.reads++
	r, err := d.db.GetCypherExecutor().Execute(ctx, stmt, args)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		return nil, err
	}
	var rows []props
	for _, v := range r.Rows {
		row := props{}
		for i, k := range r.Columns {
			row[k] = v[i]
		}
		rows = append(rows, row)
	}
	return rows, nil
}
func check(e error) {
	if e != nil {
		panic(e)
	}
}
func graph(state string) *local {
	db, e := nornicdb.Open("", nil)
	check(e)
	ctx := context.Background()
	store := db.GetStorage()
	node := func(id, label string, p props) {
		p["key"] = id
		_, e := store.CreateNode(ctx, &storage.Node{ID: storage.NodeID(id), Labels: []string{label}, Properties: p})
		check(e)
	}
	edge := func(a, kind, b string, p props) {
		check(store.CreateEdge(ctx, &storage.Edge{ID: storage.EdgeID(a + kind + b), StartNode: storage.NodeID(a), Type: kind, EndNode: storage.NodeID(b), Properties: p}))
	}
	node("alias", "Alias", props{"term": "opal crane"})
	node("subject", "Entity", props{"kind": "hoists", "title": "Bay 47"})
	edge("alias", "DENOTES", "subject", nil)
	for i, a := range aliases {
		id := fmt.Sprintf("ref%d", i)
		node(id, "Alias", props{"term": a})
		edge(id, "DENOTES", "subject", nil)
	}
	node("lane", "Lane", props{})
	edge("subject", "TRACK", "lane", props{"validFrom": "2001-01-01", "validTo": "2099-01-01"})
	for i, id := range []string{"first", "second"} {
		a, b := []string{"2001-01-01", "2024-06-01"}[i], []string{"2024-06-01", "2099-01-01"}[i]
		value := []string{"inspection", state}[i]
		node(id, "Claim", props{"since": a, "until": b, "state": value, "title": "observation", "content": "observation"})
		node("receipt"+id, "Evidence", props{"content": "Operator entered " + value})
		edge(id, "SUPPORTED_BY", "receipt"+id, nil)
		edge("lane", "TRACK", id, props{"validFrom": a, "validTo": b})
	}
	edge("subject", "START", "first", nil)
	edge("first", "NEXT", "second", nil)
	svc, e := db.GetOrCreateSearchService("nornic", store)
	check(e)
	check(svc.BuildIndexes(ctx))
	db.GetCypherExecutor().SetSearchService(svc)
	return &local{db: db}
}

func heap() uint64 {
	runtime.GC()
	var m runtime.MemStats
	runtime.ReadMemStats(&m)
	return m.HeapAlloc
}

//go:embed panel.jsonl
var panel string

//go:embed fresh.jsonl
var fresh string

var aliases = []string{"blue bike", "insurance claim", "checkout service", "northbound shipment"}

func main() {
	ctx := context.Background()
	before := heap()
	check(h.LoadHeimdallPluginsFromDir(os.Args[1], h.SubsystemHost{}))
	manager := h.GetSubsystemManager()
	check(manager.StartAll())
	if _, ok := manager.GetAction("heimdall_hugmun_ask"); !ok {
		panic("plugin missing")
	}
	fmt.Println("plugin_heap_delta_bytes", int64(heap())-int64(before))
	for _, state := range []string{"calibrated", "quarantined"} {
		d := graph(state)
		call := func(q, subject string, allowed bool) (props, error) {
			c := h.ActionContext{Context: ctx, Database: d, DatabaseAccessMode: auth.FullDatabaseAccessMode, ResolvedAccess: func(string) auth.ResolvedAccess { return auth.ResolvedAccess{Read: allowed} }, Params: props{"question": q, "subject": subject}}
			r, e := h.ExecuteAction("heimdall_hugmun_ask", c)
			if e != nil {
				return nil, e
			}
			return r.Data, nil
		}
		const current = `What is the current status of "opal crane"?`
		if _, e := call(current, "", false); e == nil || d.reads != 0 {
			panic("denial failed")
		}
		for _, tc := range []struct{ q, prev, kind, value string }{
			{current, "", "status", state},
			{"What is the current status of opal crane?", "", "status", state},
			{"What is its current status?", "opal crane", "status", state},
			{`What was the state of "opal crane" on 2024-05-31?`, "", "status", "inspection"},
			{`Cite the current status of "opal crane".`, "", "evidence", "Operator entered " + state},
			{`Show the timeline of "opal crane".`, "", "history", ""},
			{`What is the current status of "missing object"?`, "", "unknown", ""},
			{`Count "hoists" records.`, "", "count", ""},
		} {
			data, e := call(tc.q, tc.prev, true)
			check(e)
			raw, _ := json.Marshal(data)
			fmt.Println(tc.q, string(raw))
			if data["result"] != tc.kind {
				panic("wrong result type")
			}
			rows := data["rows"].([]props)
			if tc.value != "" && (len(rows) != 1 || rows[0]["value"] != tc.value) {
				panic("wrong result")
			}
			if tc.kind == "history" && (len(rows) != 2 || rows[0]["state"] != "inspection" || rows[1]["state"] != state) {
				panic("history")
			}
			if tc.kind == "count" && fmt.Sprint(rows[0]["total"]) != "1" {
				panic("count")
			}
		}
		// The panel is decoded only in this test driver. Only the text reaches Heimdall.
		for _, set := range []struct {
			label, inputs string
			names         []string
		}{{"typed", panel, aliases}, {"fresh", fresh, []string{"opal crane"}}} {
			correct, total := 0, 0
			outcomes := map[string]int{}
			cases := bufio.NewScanner(strings.NewReader(set.inputs))
			for cases.Scan() {
				var tc struct{ Text, Op string }
				check(json.Unmarshal(cases.Bytes(), &tc))
				for _, name := range set.names {
					data, e := call(strings.ReplaceAll(tc.Text, "@", name), "", true)
					check(e)
					total++
					kind := data["result"].(string)
					outcomes[tc.Op+"->"+kind]++
					rows := data["rows"].([]props)
					ok := false
					switch tc.Op {
					case "now", "evidence":
						value, typ := state, "status"
						if tc.Op == "evidence" {
							value, typ = "Operator entered "+state, "evidence"
						}
						ok = kind == typ && reflect.DeepEqual(rows, []props{{"entity": "subject", "day": time.Now().UTC().Format(time.DateOnly), "source": "receiptsecond", "claim": "second", "value": value}})
					case "recall":
						ok = kind == "recall" && len(rows) == 1 && reflect.DeepEqual(rows[0]["properties"], props{"key": "subject", "title": "Bay 47", "kind": "hoists"})
					case "history":
						ok = kind == "history" && reflect.DeepEqual(rows, []props{{"claim": "first", "lo": "2001-01-01", "hi": "2024-06-01", "state": "inspection"}, {"claim": "second", "lo": "2024-06-01", "hi": "2099-01-01", "state": state}})
					}
					if ok {
						correct++
					}
				}
			}
			check(cases.Err())
			fmt.Println(set.label, "panel", correct, total, outcomes)
		}
		var samples []int64
		d.reads = 0
		for i := 0; i < 100; i++ {
			start := time.Now()
			data, e := call(current, "", true)
			check(e)
			samples = append(samples, time.Since(start).Nanoseconds())
			if data["result"] != "status" || data["rows"].([]props)[0]["value"] != state {
				panic("regression")
			}
		}
		sort.Slice(samples, func(i, j int) bool { return samples[i] < samples[j] })
		fmt.Println("100 warm current reads p50/p95 ns", samples[49], samples[94], "queries", d.reads)
		db := d.db
		db.Close()
	}
}
