// Research only. Run against the pinned NornicDB module as described in replay.sh.
package main

import (
	"context"
	"encoding/binary"
	"encoding/json"
	"fmt"
	"os"
	"strconv"

	"github.com/orneryd/nornicdb/pkg/auth"
	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type ID = storage.NodeID
type props = map[string]any

func check(err error) {
	if err != nil {
		panic(err)
	}
}
func open(path string) *os.File { f, e := os.Open(path); check(e); return f }
func out(path string) (*json.Encoder, func()) {
	f, err := os.Create(path)
	check(err)
	return json.NewEncoder(f), func() { check(f.Close()) }
}
func matrix(path string) [][]float32 {
	f := open(path)
	defer f.Close()
	s, err := f.Stat()
	check(err)
	if s.Size()%1536 != 0 {
		panic("bad vector shape")
	}
	data := make([]float32, s.Size()/4)
	check(binary.Read(f, binary.LittleEndian, data))
	var a [][]float32
	for len(data) > 0 {
		a = append(a, data[:384:384])
		data = data[384:]
	}
	return a
}

var admin = context.Background()

const db = "study"

func principal(role string) *auth.FineGrainedRequest {
	defs := []auth.FineGrainedEntitlement{
		{ID: "call", Action: "database.procedure.execute", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedDatabase, Properties: []string{"db.retrieve"}}},
		{ID: "db", Action: "database.access", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedDatabase}},
		{ID: "pages", Action: "graph.node.traverse", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedNode, Types: []string{"Page"}}},
		{ID: "fields", Action: "graph.node.property.read", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedNode, Types: []string{"Page"}}},
		{ID: "vec", Action: "graph.node.embedding.read", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedNode, Types: []string{"Page"}}},
		{ID: "links", Action: "graph.relationship.traverse", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedRelationship, Types: []string{"LITERAL", "EXPANDED"}}},
		{ID: "bounds", Action: "graph.relationship.property.read", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedRelationship, Properties: []string{"validFrom", "validTo"}}},
		{ID: "lo", Action: "graph.relationship.property.read", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedRelationship, Properties: []string{"lo"}}},
		{ID: "restricted", Action: "graph.relationship.traverse", Scope: auth.FineGrainedScope{Kind: auth.FineGrainedRelationship, Types: []string{"STAFF"}}},
	}
	policy, e := auth.CompileFineGrainedPolicy(auth.GraphFineGrainedActions(), auth.FineGrainedCatalog{Definitions: defs, Assignments: map[string][]string{
		"reader": {"call", "db", "pages", "fields", "vec", "links", "bounds"},
		"blind":  {"db", "pages", "fields", "links", "lo"},
		"staff":  {"db", "pages", "fields", "vec", "links", "bounds", "restricted"},
		"text":   {"db", "pages", "fields", "links", "bounds"},
	}})
	check(e)
	return &auth.FineGrainedRequest{Access: policy.ForRoles([]string{role}), DatabaseID: func(string) string { return "study-id" }, Fingerprint: "study-" + role}
}

type item struct {
	ID, Text          string
	Pages             []string
	Literal, Expanded [][2]int
}

func num(i int) ID { return ID(strconv.Itoa(i)) }
func run(q item, v [][]float32) props {
	raw := storage.NewMemoryEngine()
	defer raw.Close()
	g := storage.NewNamespacedEngine(raw, db)
	svc := search.NewService(g, 384, nil)
	defer svc.Close()
	svc.SetSearchResultCachePolicy(0, 0)
	exec := cypher.NewStorageExecutor(g)
	exec.SetSearchService(svc)
	ctx := auth.WithFineGrainedRequest(admin, principal("reader"))
	n := len(q.Pages)
	for i, text := range q.Pages {
		node := &storage.Node{ID: num(i), Labels: []string{"Page"}, Properties: props{"content": text}, ChunkEmbeddings: [][]float32{v[i]}, NamedEmbeddings: map[string][]float32{"title": v[n+i], "body": v[2*n+i]}}
		_, e := g.CreateNode(admin, node)
		check(e)
		indexed := *node
		if os.Getenv("INDEX_ALL") != "1" {
			indexed.NamedEmbeddings = nil
		}
		check(svc.IndexNode(&indexed))
	}
	for _, kind := range []string{"LITERAL", "EXPANDED"} {
		links := q.Literal
		if kind == "EXPANDED" {
			links = q.Expanded
		}
		for i, ab := range links {
			check(g.CreateEdge(admin, &storage.Edge{ID: storage.EdgeID(fmt.Sprintf("%s%d", kind, i)), StartNode: num(ab[0]), EndNode: num(ab[1]), Type: kind, Properties: props{"validFrom": "2026-01-01", "validTo": "2026-01-02"}}))
		}
	}
	r := props{"ID": q.ID}
	for _, a := range []struct {
		name, kind    string
		joint, fields bool
	}{
		{"Flat", "", false, false}, {"Literal", "LITERAL", false, false}, {"Joint", "LITERAL", true, false}, {"Expanded", "EXPANDED", false, false}, {"Both", "EXPANDED", true, false}, {"Fields", "EXPANDED", true, true},
	} {
		req := props{"query": q.Text, "embedding": v[3*n], "limit": 100, "rrfK": 60, "minSimilarity": -1.0, "minRRFScore": 0.0, "vectorWeight": 1.0, "bm25Weight": 1.0}
		if a.kind != "" {
			req["limit"] = 4
			req["guided"] = props{"type": a.kind, "width": 8, "pool": 100, "joint": a.joint, "fields": a.fields, "asOf": "2026-01-01"}
		}
		res, e := exec.Execute(ctx, "CALL db.retrieve($request) YIELD node,vector_rank,bm25_rank RETURN id(node) AS uid,vector_rank,bm25_rank", props{"request": req})
		check(e)
		ids := []int{}
		bm, vec := 0, 0
		for _, row := range res.Rows {
			i, e := strconv.Atoi(fmt.Sprint(row[0]))
			check(e)
			ids = append(ids, i)
			for j, x := range []*int{&vec, &bm} {
				rr, e := strconv.Atoi(fmt.Sprint(row[j+1]))
				check(e)
				if rr > 0 {
					*x++
				}
			}
		}
		if a.kind == "" {
			r["BM"] = bm
			r["Dense"] = vec
			if vec == 0 || len(ids) != n {
				panic(fmt.Sprintf("invalid pool n=%d ids=%v dense=%d", n, ids, vec))
			}
		}
		r[a.name] = ids
	}
	return r
}
func main() {
	check(os.Setenv("NORNICDB_VECTOR_CPU_BRUTE_MAX_N", "20000"))
	check(os.Setenv("NORNICDB_EXPERIMENTAL_GUIDED_TRAVERSAL_ENABLED", "true"))
	f := open("hot.jsonl")
	defer f.Close()
	dec := json.NewDecoder(f)
	enc, done := out("ranks.jsonl")
	defer done()
	v := matrix("hot.bin")
	count := 0
	for dec.More() {
		var q item
		check(dec.Decode(&q))
		stride := 3*len(q.Pages) + 1
		check(enc.Encode(run(q, v[:stride])))
		v = v[stride:]
		count++
	}
	if len(v) != 0 || count != 400 {
		panic("incomplete sample")
	}
	fmt.Println("completed", count)
}
