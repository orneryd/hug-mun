// Command recall compares scoped retrieval strategies on a caller-supplied
// corpus. Its input omits answer keys and relevance judgments.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"runtime/pprof"
	"time"

	nd "github.com/orneryd/nornicdb/pkg/nornicdb"
	"github.com/orneryd/nornicdb/pkg/search"
	"github.com/orneryd/nornicdb/pkg/storage"
)

type item struct {
	ID, Scope, Text, Stem, KW, Parent, Section string
	Depth                                      int
	Vec                                        []float32
}
type corpus struct{ Items, Queries []item }
type ranking map[string][]string

func must(err error) {
	if err != nil {
		panic(err)
	}
}

func main() {
	prof, err := os.Create("recall.cpu")
	must(err)
	defer prof.Close()
	must(pprof.StartCPUProfile(prof))
	defer pprof.StopCPUProfile()
	f, err := os.Create("rankings.json")
	must(err)
	defer f.Close()
	compare(context.Background(), os.Stdin, f)
}

func compare(ctx context.Context, input io.Reader, output io.Writer) {
	var data corpus
	must(json.NewDecoder(input).Decode(&data))
	if len(data.Items) == 0 {
		panic("expected documents")
	}
	out := make([]ranking, len(data.Queries))
	for i := range out {
		out[i] = ranking{}
	}
	run(ctx, data, out, false)
	run(ctx, data, out, true)
	must(json.NewEncoder(output).Encode(out))
}

func run(ctx context.Context, d corpus, out []ranking, stem bool) {
	dir, err := os.MkdirTemp("", "recall-")
	must(err)
	defer os.RemoveAll(dir)
	cfg := nd.DefaultConfig()
	cfg.Database.EncryptionMode = "plaintext"
	cfg.Database.AsyncWritesEnabled = false
	dims := len(d.Items[0].Vec)
	if dims > 0 {
		cfg.Memory.EmbeddingDimensions = dims
	}
	cfg.Memory.EmbeddingEnabled = false
	cfg.Memory.AutoLinksEnabled = false
	cfg.Memory.DecayEnabled = true
	cfg.Memory.SearchBM25Enabled = true
	cfg.Memory.SearchVectorEnabled = dims > 0
	db, err := nd.Open(dir, cfg)
	must(err)
	defer func() { must(db.Close()) }()
	docs := map[string]item{}
	now := time.Now()
	for _, v := range d.Items {
		if _, ok := docs[v.ID]; ok || v.ID == "" || v.Scope == "" || len(v.Vec) != dims {
			panic("bad document")
		}
		if stem {
			v.Text = v.Stem
		}
		docs[v.ID] = v
		labels := []string{"MemoryEpisode", v.Scope}
		if v.Section != "" {
			labels = append(labels, v.Section)
		}
		node := &storage.Node{ID: storage.NodeID(v.ID), Labels: labels, Properties: map[string]any{"content": v.Text}, CreatedAt: now, UpdatedAt: now}
		if dims > 0 {
			node.ChunkEmbeddings = [][]float32{v.Vec}
		}
		_, err = db.GetStorage().CreateNode(ctx, node)
		must(err)
	}
	replies := map[string]string{}
	for _, v := range d.Items {
		if v.Parent == "" {
			continue
		}
		parent, ok := docs[v.Parent]
		if !ok || parent.Scope != v.Scope || parent.Section != v.Section || v.Parent == v.ID || replies[v.Parent] != "" {
			panic("invalid reply")
		}
		_, err := db.CreateEdge(ctx, v.Parent, v.ID, "HAS_REPLY", nil)
		must(err)
		replies[v.Parent] = v.ID
	}
	if len(replies) > 0 {
		rows, err := db.ExecuteCypher(ctx, "MATCH (a:MemoryEpisode)-[:HAS_REPLY]->(b:MemoryEpisode) RETURN id(a), id(b)", nil)
		must(err)
		if len(rows.Rows) != len(replies) {
			panic("reply count mismatch")
		}
		confirmed := map[string]string{}
		for _, row := range rows.Rows {
			from, to := fmt.Sprint(row[0]), fmt.Sprint(row[1])
			if replies[from] != to || confirmed[from] != "" {
				panic(fmt.Sprintf("wrong link %v", row))
			}
			confirmed[from] = to
		}
		replies = confirmed
	}
	must(db.BuildSearchIndexes(ctx))
	result, err := db.ExecuteCypher(ctx, "MATCH (n:MemoryEpisode) RETURN count(n)", nil)
	must(err)
	if fmt.Sprint(result.Rows) != fmt.Sprintf("[[%d]]", len(docs)) {
		panic("unexpected corpus size")
	}
	for i, q := range d.Queries {
		kw := q.KW
		prefix := ""
		if stem {
			kw = q.Stem
			prefix = "porter-"
		}
		if q.Scope == "" || len(q.Vec) != dims {
			panic("bad query")
		}
		limits := []int{10, 40}
		label := q.Scope
		if q.Section != "" {
			label = q.Section
		}
		if q.Depth > 0 {
			limits = []int{q.Depth}
		}
		for _, limit := range limits {
			for _, mode := range []string{"keyword", "vector", "hybrid"} {
				if (stem && mode == "vector") || (dims == 0 && mode != "keyword") {
					continue
				}
				// Paired depth requests consume only the three channels used by the reranker.
				if q.Depth > 0 && !stem && mode != "vector" {
					continue
				}
				started := time.Now()
				var hits []*nd.SearchResult
				if mode == "keyword" {
					hits, err = db.Search(ctx, kw, []string{label}, limit)
				} else {
					options := search.DefaultSearchOptions()
					floor := 0.0
					options.MinSimilarity = &floor
					options.Limit = limit
					options.Types = []string{label}
					text := kw
					if mode == "vector" {
						text = ""
					}
					hits, err = db.HybridSearchWithOptions(ctx, text, q.Vec, options)
				}
				must(err)
				key := fmt.Sprintf("%s%s-%d", prefix, mode, limit)
				if q.Depth > 0 {
					fmt.Fprintf(os.Stderr, "search_ns %d %s %d\n", i, key, time.Since(started).Nanoseconds())
				}
				out[i][key] = []string{}
				seen := map[string]bool{}
				for _, hit := range hits {
					id := hit.Node.ID
					v, ok := docs[id]
					if !ok || v.Scope != q.Scope || (q.Section != "" && v.Section != q.Section) || hit.Node.Properties["content"] != v.Text || seen[id] {
						panic("duplicate or invalid hit " + id)
					}
					seen[id] = true
					out[i][key] = append(out[i][key], id)
				}
				if len(replies) > 0 {
					out[i]["linked-"+key] = expand(out[i][key], replies, limit)
				}
				if len(hits) > limit {
					panic("over limit")
				}
			}
		}
	}
}

// expand charges each linked reply against the same turn budget as any other hit.
func expand(hits []string, replies map[string]string, limit int) []string {
	var ids []string
	seen := map[string]bool{}
	for _, id := range hits {
		for _, k := range []string{id, replies[id]} {
			if k != "" && !seen[k] && len(ids) < limit {
				seen[k] = true
				ids = append(ids, k)
			}
		}
	}
	return ids
}
