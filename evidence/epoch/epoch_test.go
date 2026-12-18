// Package epoch exercises typed proposals against an isolated embedded graph.
package epoch

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/orneryd/nornicdb/pkg/cypher"
	"github.com/orneryd/nornicdb/pkg/storage"
	"github.com/stretchr/testify/require"
)

type record = map[string]any
type pair struct{ Lhs, Rhs record }
type runner func(string, record) [][]any

func graph(t *testing.T) runner {
	t.Helper()
	db, err := storage.NewBadgerEngineInMemory()
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, db.Close()) })
	ex := cypher.NewStorageExecutor(storage.NewNamespacedEngine(db, "epochs"))
	run := func(q string, p record) [][]any {
		t.Helper()
		r, err := ex.Execute(t.Context(), q, p)
		require.NoError(t, err, q)
		return r.Rows
	}
	run("CREATE CONSTRAINT status_epoch FOR (s:State) REQUIRE temporal.epoch(s.since,s.until) GROUP BY s.scope,s.subject,s.axis", nil)
	run("CREATE INDEX span_key FOR (s:Span) ON (s.uid)", nil)
	run("CREATE INDEX origin_key FOR (s:Origin) ON (s.uid)", nil)
	return run
}

const spanFields = "uid:$uid,scope:$scope,turn:$turn,day:$day,amount:$amount,factor:$factor,role:$role,clean:$clean,same:$same,direct:$direct,ended:$ended,immediate:$immediate"
const ingest = "CREATE (s:Span {" + spanFields + "})"

const validSpan = `s.scope <> '' AND s.turn > 0 AND s.day > 0 AND s.clean = true AND s.same = true
AND s.amount > 0 AND s.amount <= 999 AND (s.factor = 1 OR s.factor = 7)
AND s.day + s.amount * s.factor <= 3652059
`

const interval = `MATCH (s:Span {uid:$uid})
WHERE ` + validSpan + `AND ((s.role = 'S' AND s.direct = true) OR (s.role = 'H' AND s.ended = true AND s.immediate = true))
RETURN s.day + s.amount * s.factor AS stop`

const pointProps = "uid:$uid,scope:$scope,turn:$turn,day:$day,score:$score,runner:$runner,eligible:$eligible"
const elapsed = `MATCH (a:Origin)-[:COMPARE]->(b:Target)
WHERE a.uid = $uid AND b.uid = $uid AND a.scope <> '' AND a.scope = b.scope
AND a.turn > 0 AND b.turn > 0 AND a.turn <> b.turn
AND a.day > 0 AND b.day > 0 AND a.day <= 3652059 AND b.day <= 3652059
AND a.score >= 2 AND b.score >= 2 AND a.score > a.runner AND b.score > b.runner
AND a.eligible = true AND b.eligible = true AND a.day <= b.day
RETURN b.day - a.day AS days`

func params(uid int, r record) record {
	p := record{"uid": int64(uid)}
	for k, v := range r {
		if x, ok := v.(float64); ok {
			v = int64(x)
		}
		p[k] = v
	}
	return p
}

func scalar(t *testing.T, rows [][]any) any {
	t.Helper()
	if len(rows) == 0 {
		return nil
	}
	require.Len(t, rows, 1)
	require.Len(t, rows[0], 1)
	switch n := rows[0][0].(type) {
	case int64:
		return n
	case float64:
		require.Equal(t, float64(int64(n)), n)
		return int64(n)
	default:
		t.Fatalf("unexpected scalar %#v", n)
		return nil
	}
}

func compute(t *testing.T, spans []record, pairs []pair) [2][]any {
	t.Helper()
	run := graph(t)
	out := [2][]any{make([]any, len(spans)), make([]any, len(pairs))}
	for i, s := range spans {
		p := params(i, s)
		run(ingest, p)
		stop := scalar(t, run(interval, p))
		out[0][i] = stop
		if stop != nil {
			// An isolated candidate stream is a hypothesis, never a factual timeline.
			p["stop"] = stop
			run("CREATE (n:State {scope:$scope,subject:$turn,axis:'candidate',since:$day,until:$stop,provenance:'inferred'})", p)
			require.Equal(t, [][]any{{p["day"], stop, "inferred"}}, run("MATCH (s:State {scope:$scope,subject:$turn}) RETURN s.since,s.until,s.provenance", p))
		}
	}
	for i, q := range pairs {
		p := params(i, q.Lhs)
		run("CREATE (a:Origin {"+pointProps+"})", p)
		run("CREATE (b:Target {"+pointProps+"})", params(i, q.Rhs))
		run("MATCH (a:Origin {uid:$uid}), (b:Target {uid:$uid}) CREATE (a)-[:COMPARE]->(b)", p)
		out[1][i] = scalar(t, run(elapsed, p))
	}
	return out
}

func TestBounds(t *testing.T) {
	s := record{"scope": "red", "turn": int64(1), "day": int64(100), "amount": int64(2), "factor": int64(7), "role": "H", "clean": true, "same": true, "direct": false, "ended": true, "immediate": true}
	a := record{"scope": "red", "turn": int64(1), "day": int64(91), "score": int64(3), "runner": int64(1), "eligible": true}
	b := record{"scope": "red", "turn": int64(2), "day": int64(103), "score": int64(2), "runner": int64(0), "eligible": true}
	got := compute(t, []record{s}, []pair{{a, b}})
	require.Equal(t, [2][]any{{int64(114)}, {int64(12)}}, got)
	s["immediate"] = false
	b["runner"] = int64(2)
	require.Equal(t, [2][]any{{nil}, {nil}}, compute(t, []record{s}, []pair{{a, b}}))
}

func TestReplay(t *testing.T) {
	dir := os.Getenv("HUG_EPOCH")
	if dir == "" {
		t.Skip("private replay not selected")
	}
	var rows struct {
		Spans []record
		Pairs []pair
	}
	data, err := os.ReadFile(filepath.Join(dir, "requests.json"))
	require.NoError(t, err)
	require.NoError(t, json.Unmarshal(data, &rows))
	require.NotEmpty(t, rows.Spans)
	require.NotEmpty(t, rows.Pairs)
	raw, err := json.Marshal(compute(t, rows.Spans, rows.Pairs))
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "cypher.json"), raw, 0600))
}
