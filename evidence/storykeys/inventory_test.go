//go:build storykeys

package storykeys

import (
	"os"
	"slices"
	"testing"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/storage"
)

const chronology = `MATCH (m:Passage) WHERE m.scope = $scope
RETURN m.key AS source,m.tick AS tick,m.speaker AS speaker,m.content AS quote,
m.path AS path,m.anchor AS anchor,m.section AS section ORDER BY tick`

func TestInventory(t *testing.T) {
	dir := os.Getenv("STORY_DIR")
	if dir == "" || os.Getenv("STORY_ALL") != "1" {
		t.Skip("full BEAM export required")
	}
	var manifest map[string]string
	load(study, "manifest.json", &manifest)
	var names []string
	for k := range manifest {
		if k != "fiction" {
			names = append(names, k)
		}
	}
	slices.Sort(names)
	out := tally{}
	for _, k := range names {
		if !t.Run(k, func(t *testing.T) {
			rows := sources(dir, k)
			db := storage.NewMemoryEngine()
			defer db.Close()
			store := storage.NewNamespacedEngine(db, "inventory")
			var section int64
			for batch := range slices.Chunk(rows, 256) {
				var nodes []*storage.Node
				for _, p := range batch {
					if p.Anchor != nil && p.Anchor != "" {
						section++
					}
					nodes = append(nodes, &storage.Node{ID: storage.NodeID(p.Key), Labels: []string{"Passage"}, Properties: props{"key": p.Key, "scope": p.Scope, "speaker": p.Speaker, "tick": p.Tick, "content": p.Text, "path": encode(p.Path), "anchor": encode(p.Anchor), "section": section}})
				}
				must(store.BulkCreateNodes(t.Context(), nodes))
			}
			result, e := cypher.NewStorageExecutor(store).Execute(t.Context(), chronology, props{"scope": k})
			must(e)
			if len(result.Rows) != len(rows) {
				t.Fatal(k, len(result.Rows), len(rows))
			}
			section = 0
			for i, row := range result.Rows {
				p := rows[i]
				if p.Anchor != nil && p.Anchor != "" {
					section++
				}
				if row[0] != p.Key || row[1] != p.Tick || row[2] != p.Speaker || row[3] != p.Text || row[4] != encode(p.Path) || row[5] != encode(p.Anchor) || row[6] != section {
					t.Fatal("changed", i)
				}
				if section == 0 {
					out["beforeFirstAnchor"]++
				}
			}
			out["anchors"] += int(section)
			out["messages"] += len(rows)
			out["histories"]++
		}) {
			t.FailNow()
		}
	}
	if len(names) != 100 {
		t.Fatal(len(names))
	}
	save(dir, "inventory.json", out)
}
