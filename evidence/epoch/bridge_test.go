package epoch

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/stretchr/testify/require"
)

// The hypothesis edge identifies a candidate handoff. Order alone cannot admit it.
const transfer = `MATCH (a:Prior)-[:POSSIBLE_HANDOFF]->(s:Span)
WHERE a.uid = $uid AND s.uid = $uid AND a.scope = s.scope
AND a.subject = s.subject AND s.subject <> '' AND a.turn > 0 AND a.turn < s.turn
AND a.until = s.day AND s.role = 'H' AND s.schedule = false
AND ` + validSpan + ` AND s.ended = true AND s.immediate = true
RETURN a.until + s.amount * s.factor AS stop`

const project = `MATCH (s:Span {uid:$uid})
WHERE s.schedule = true AND s.role = 'S' AND s.direct = true
AND ` + validSpan + `
RETURN s.day + s.amount * s.factor AS stop`

type edge struct {
	Span                              record
	Subject, PriorScope, PriorSubject string
	PriorTurn, PriorEnd               int64
	Schedule                          bool
}

func bridge(t *testing.T, run runner, i int, e edge) [2]any {
	t.Helper()
	p := params(i, e.Span)
	p["priorScope"], p["priorSubject"], p["subject"] = e.PriorScope, e.PriorSubject, e.Subject
	p["priorTurn"], p["priorEnd"], p["schedule"] = e.PriorTurn, e.PriorEnd, e.Schedule
	run("CREATE (s:Span {subject:$subject,schedule:$schedule,"+spanFields+"})", p)
	var stop any
	if !e.Schedule {
		run("CREATE (a:Prior {uid:$uid,scope:$priorScope,subject:$priorSubject,turn:$priorTurn,until:$priorEnd})", p)
		run("MATCH (a:Prior {uid:$uid}), (s:Span {uid:$uid}) CREATE (a)-[:POSSIBLE_HANDOFF]->(s)", p)
		stop = scalar(t, run(transfer, p))
		if stop != nil {
			p["stop"] = stop
			run("CREATE (s:State {subject:$subject,scope:$scope,axis:'phase',since:$priorEnd,until:$stop,uid:$uid,provenance:'inferred'})", p)
			run("MATCH (a:Prior {uid:$uid}), (n:State {uid:$uid}) CREATE (a)-[:PRECEDES]->(n)", p)
			require.Equal(t, [][]any{{p["priorEnd"], stop}}, run("MATCH (a:Prior {uid:$uid})-[:PRECEDES]->(n:State) RETURN n.since,n.until", p))
		}
	}
	projected := scalar(t, run(project, p))
	if projected != nil {
		p["stop"] = projected
		run("CREATE (s:Projection {uid:$uid,scope:$scope,since:$day,until:$stop,provenance:'schedule'})", p)
		require.Equal(t, [][]any{{projected}}, run("MATCH (s:Projection {uid:$uid}) RETURN s.until", p))
		require.Empty(t, run("MATCH (s:State {scope:$scope}) RETURN s.until", p))
	}
	return [2]any{stop, projected}
}

func TestHandoff(t *testing.T) {
	run := graph(t)
	run("CREATE (s:State {subject:'Red',scope:'c',axis:'phase',since:20,until:30,provenance:'stated'})", nil)
	s := record{"scope": "c", "turn": int64(2), "day": int64(30), "amount": int64(2), "factor": int64(7), "role": "H", "clean": true, "same": true, "direct": false, "ended": true, "immediate": true}
	e := edge{Span: s, Subject: "Red", PriorScope: "c", PriorSubject: "Red", PriorTurn: 1, PriorEnd: 30}
	require.Equal(t, [2]any{int64(44), nil}, bridge(t, run, 1, e))
	for tick, want := range map[int64]string{29: "stated", 30: "inferred", 43: "inferred", 44: ""} {
		got := run("MATCH (s:State {subject:'Red'}) WHERE s.since <= $tick AND s.until > $tick RETURN s.provenance", record{"tick": tick})
		if want == "" {
			require.Empty(t, got)
		} else {
			require.Equal(t, [][]any{{want}}, got)
		}
	}
	e.PriorSubject = "Blue"
	require.Equal(t, [2]any{}, bridge(t, run, 2, e))
	e.PriorSubject = "Red"
	e.PriorEnd = 28
	require.Equal(t, [2]any{}, bridge(t, run, 3, e))
	e.PriorEnd = 30
	e.PriorTurn = 2
	require.Equal(t, [2]any{}, bridge(t, run, 4, e))
}

func TestCrossReport(t *testing.T) {
	dir := os.Getenv("HUG_BRIDGE")
	if dir == "" {
		t.Skip("private cross-report inputs not selected")
	}
	data, err := os.ReadFile(filepath.Join(dir, "bridges.json"))
	require.NoError(t, err)
	var edges []edge
	require.NoError(t, json.Unmarshal(data, &edges))
	require.NotEmpty(t, edges)
	run := graph(t)
	out := make([][2]any, len(edges))
	for i, e := range edges {
		out[i] = bridge(t, run, i, e)
	}
	raw, err := json.Marshal(out)
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "bridge-cypher.json"), raw, 0600))
}
