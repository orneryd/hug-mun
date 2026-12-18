package epoch

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/stretchr/testify/require"
)

// A reported day is stored separately even if it cannot close the activity.
const activityDate = `CREATE (a:Activity {uid:$uid,scope:$scope,subject:$entity,turn:$turn,days:$days})
 -[:CANDIDATE_DATE {role:$role,convention:$convention,supported:$supported}]->
 (d:DateMention {day:$day})`

const backward = `MATCH (a:Activity {uid:$uid})-[r:CANDIDATE_DATE]->(d:DateMention)
 WHERE r.role = 'E' AND r.supported = true AND r.convention = $counting
 AND a.scope <> '' AND a.subject <> '' AND a.turn > 0 AND d.day > 0
 AND a.days > 0 AND a.days < d.day + $delta AND d.day + $delta <= 3652059
 RETURN d.day + $delta - a.days AS first, d.day + $delta AS stop`

const historyBlock = `MATCH (a:Activity {uid:$uid})-[:CHECKS]->(h:History)
WHERE h.scope = a.scope AND h.subject = a.subject AND h.turn > 0 AND h.turn < a.turn
AND ((h.stop > 0 AND $first < h.stop AND h.day < $stop) OR
(h.stop = 0 AND ((h.boundary = 'start' AND h.day <> $first) OR (h.boundary = 'stop' AND h.day <> $stop))))
RETURN h.turn`

func observe(t *testing.T, run runner, i int, r record) []any {
	t.Helper()
	p := params(i, r)
	run(activityDate, p)
	for _, f := range p["history"].([]any) {
		run("MATCH (a:Activity {uid:$uid}) CREATE (a)-[:CHECKS]->(:History {scope:$scope,subject:$entity,turn:$turn,day:$day,stop:$stop,boundary:$boundary})", params(i, f.(record)))
	}
	if p["role"] == "O" || p["role"] == "M" {
		run(`MATCH (a:Activity {uid:$uid})-[:CANDIDATE_DATE]->(d:DateMention)
 CREATE (a)-[:HAS_OBSERVATION]->(:Observation {kind:$role,day:d.day,provenance:'tentative'})`, p)
		require.Equal(t, [][]any{{p["day"]}}, run("MATCH (a:Activity {uid:$uid})-[:HAS_OBSERVATION]->(o:Observation) RETURN o.day", p))
	}
	for delta, mode := range []string{"exclusive", "inclusive"} {
		p["counting"], p["delta"] = mode, int64(delta)
		rows := run(backward, p)
		if len(rows) == 0 {
			continue
		}
		require.Len(t, rows, 1)
		p["first"], p["stop"] = rows[0][0], rows[0][1]
		if len(run(historyBlock, p)) != 0 {
			return nil
		}
		run(`MATCH (a:Activity {uid:$uid}) CREATE (a)-[:INFERRED_RANGE]->(:State {scope:$scope,subject:$entity,axis:'activity',since:$first,until:$stop,provenance:'inferred'})`, p)
		require.Equal(t, rows, run("MATCH (a:Activity {uid:$uid})-[:INFERRED_RANGE]->(n:State) RETURN n.since,n.until", p))
		return rows[0]
	}
	require.Empty(t, run("MATCH (a:Activity {uid:$uid})-[:INFERRED_RANGE]->(s:State) RETURN s.since", p))
	return nil
}

func TestObservation(t *testing.T) {
	run := graph(t)
	a := record{"role": "O", "convention": "inclusive", "day": int64(100), "days": int64(14), "entity": "A", "scope": "x", "turn": int64(4), "supported": true, "history": []any{}}
	require.Nil(t, observe(t, run, 1, a))
	a["role"] = "E"
	a["history"] = []any{record{"entity": "A", "scope": "x", "turn": int64(2), "day": int64(80), "stop": int64(88), "boundary": ""}}
	require.Nil(t, observe(t, run, 2, a))
	a["history"] = []any{}
	require.Equal(t, []any{int64(87), int64(101)}, observe(t, run, 3, a))
	a["scope"] = "y"
	a["convention"] = "exclusive"
	require.Equal(t, []any{int64(86), int64(100)}, observe(t, run, 4, a))
}

func TestObservationReplay(t *testing.T) {
	dir := os.Getenv("HUG_OBSERVATION")
	if dir == "" {
		t.Skip("private observation trial not selected")
	}
	raw, err := os.ReadFile(filepath.Join(dir, "typed.json"))
	require.NoError(t, err)
	var rows []record
	require.NoError(t, json.Unmarshal(raw, &rows))
	require.NotEmpty(t, rows)
	run := graph(t)
	var results [][]any
	for i, r := range rows {
		results = append(results, observe(t, run, i+1, r))
	}
	data, err := json.Marshal(results)
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "cypher.json"), data, 0600))
}
