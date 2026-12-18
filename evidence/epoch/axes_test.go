package epoch

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/stretchr/testify/require"
)

// Identity and status must be supplied separately from the temporal role.
// The cross-report path also requires the source-checked predecessor.
type axisInput struct {
	Span                         record
	Identity, Status, PriorScope string
	Previous                     int64
	Schedule                     bool
}

const axisProposal = "CREATE (s:Span {" + spanFields + ",who:$who,phase:$phase,priorScope:$priorScope,prior:$prior,schedule:$schedule})"
const agree = `MATCH (s:Span {uid:$uid})
WHERE s.who = 'S' AND s.scope = s.priorScope AND s.prior > 0 AND s.prior <= s.turn
AND (s.prior = s.turn OR s.role = 'H')
AND ` + validSpan + `AND ((s.role = 'S' AND s.direct = true) OR (s.role = 'H' AND s.ended = true AND s.immediate = true))`
const admit = agree + ` AND s.phase = 'A' AND s.schedule = false
RETURN s.day + s.amount * s.factor AS stop`
const forecast = agree + ` AND (s.phase = 'P' OR s.phase = 'A') AND s.schedule = true AND s.role = 'S'
RETURN s.day + s.amount * s.factor AS stop`

func axes(t *testing.T, run runner, i int, a axisInput) [2]any {
	t.Helper()
	p := params(i, a.Span)
	p["who"], p["phase"], p["priorScope"], p["prior"], p["schedule"] = a.Identity, a.Status, a.PriorScope, a.Previous, a.Schedule
	run(axisProposal, p)
	got := [2]any{scalar(t, run(admit, p)), scalar(t, run(forecast, p))}
	if stop := got[0]; stop != nil {
		require.Nil(t, got[1])
		p["stop"] = stop
		// Isolate each candidate. Admission does not establish a global identity.
		run("CREATE (n:State {subject:$uid,axis:'duration',scope:$scope,since:$day,until:$stop,provenance:'inferred'})", p)
		run("MATCH (s:Span {uid:$uid}), (n:State {subject:$uid}) CREATE (s)-[:SUPPORTS]->(n)", p)
		require.Equal(t, [][]any{{p["day"], stop, "inferred"}}, run("MATCH (s:Span {uid:$uid})-[:SUPPORTS]->(n:State) RETURN n.since,n.until,n.provenance", p))
	} else if stop := got[1]; stop != nil {
		p["stop"] = stop
		run("CREATE (n:Projection {uid:$uid,scope:$scope,since:$day,until:$stop,provenance:'schedule'})", p)
		require.Equal(t, [][]any{{stop}}, run("MATCH (n:Projection {uid:$uid}) RETURN n.until", p))
		require.Empty(t, run("MATCH (n:State {subject:$uid}) RETURN n.until", p))
	}
	return got
}

func TestSeparateAxes(t *testing.T) {
	run := graph(t)
	span := record{"scope": "c", "turn": int64(3), "day": int64(90), "amount": int64(2), "factor": int64(7), "clean": true, "same": true, "direct": false, "ended": true, "immediate": true, "role": "H"}
	a := axisInput{span, "S", "A", "c", 1, false}
	require.Equal(t, [2]any{int64(104), nil}, axes(t, run, 0, a))
	for i, change := range []func(*axisInput){
		func(q *axisInput) { q.Identity = "D" },
		func(q *axisInput) { q.Status = "P" },
		func(q *axisInput) { q.Previous = 4 },
		func(q *axisInput) { q.PriorScope = "b" },
		func(q *axisInput) { q.Schedule = true },
	} {
		b := a
		change(&b)
		require.Equal(t, [2]any{}, axes(t, run, i+1, b))
	}
	span["direct"], span["role"] = true, "S"
	require.Equal(t, [2]any{}, axes(t, run, 6, a))
	a.Previous = 3
	a.Status = "P"
	a.Schedule = true
	require.Equal(t, [2]any{nil, int64(104)}, axes(t, run, 7, a))
}

func TestAxesReplay(t *testing.T) {
	dir := os.Getenv("HUG_AXES")
	if dir == "" {
		t.Skip("private axes data not selected")
	}
	buf, err := os.ReadFile(filepath.Join(dir, "typed.json"))
	require.NoError(t, err)
	var inputs []axisInput
	require.NoError(t, json.Unmarshal(buf, &inputs))
	require.NotEmpty(t, inputs)
	run := graph(t)
	out := make([][2]any, len(inputs))
	for i, r := range inputs {
		out[i] = axes(t, run, i, r)
	}
	raw, err := json.Marshal(out)
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "axes-cypher.json"), raw, 0600))
}
