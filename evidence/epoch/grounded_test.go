package epoch

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/stretchr/testify/require"
)

type citation struct{ Source, Left, Text, Right, Marker string }
type claim struct {
	Axis                     axisInput
	DateQuote, DurationQuote citation
	Entity, Named, Boundary  string
	History                  []record
}

const quoteMatch = `MATCH (s:Span {uid:$uid})
WHERE $dm <> '' AND $tm <> '' AND $dq CONTAINS $dm AND $tq CONTAINS $tm
AND $ds = ($dl + $dq + $dr) AND $ts = ($tl + $tq + $tr)
RETURN s.uid`

const conflict = `MATCH (s:Span {uid:$uid})-[:CHECKS]->(h:History)
WHERE h.scope = s.scope AND h.subject = $entity AND h.turn > 0 AND h.turn < s.turn
AND ((h.stop = 0 AND h.boundary = $boundary AND h.day <> s.day)
OR (h.stop > 0 AND s.day < h.stop AND h.day < s.day + s.amount * s.factor))
RETURN h.turn`

// Replay immutable as-of snapshots. Only an accepted row writes a State.
func grounded(t *testing.T, run runner, i int, c claim) [2]any {
	t.Helper()
	a := c.Axis
	p := params(i, a.Span)
	p["who"], p["phase"], p["priorScope"], p["prior"], p["schedule"] = a.Identity, a.Status, a.PriorScope, a.Previous, a.Schedule
	p["entity"], p["named"], p["boundary"] = c.Entity, c.Named, c.Boundary
	for key, q := range map[string]citation{"d": c.DateQuote, "t": c.DurationQuote} {
		p[key+"s"], p[key+"l"], p[key+"q"], p[key+"r"], p[key+"m"] = q.Source, q.Left, q.Text, q.Right, q.Marker
	}
	run(axisProposal, p)
	for _, h := range c.History {
		run(`MATCH (s:Span {uid:$uid}) CREATE (s)-[:CHECKS]->(:History {scope:$scope,subject:$entity,turn:$turn,day:$day,stop:$stop,boundary:$boundary})`, params(i, h))
	}
	quotes := scalar(t, run(quoteMatch, p)) != nil
	if !quotes || len(run(conflict, p)) != 0 {
		return [2]any{quotes, nil}
	}
	stop := scalar(t, run(agree+` AND s.phase = 'A' AND s.schedule = false
 AND $entity <> '' AND $entity = $named AND $boundary <> ''
 RETURN s.day + s.amount * s.factor AS stop`, p))
	if stop != nil {
		p["stop"] = stop
		run(`MATCH (s:Span {uid:$uid}) CREATE (s)-[:SUPPORTS]->(:State {scope:$scope,subject:$entity,axis:'phase',since:$day,until:$stop,provenance:'inferred'})`, p)
		require.Equal(t, [][]any{{c.Entity, p["day"], stop}}, run("MATCH (s:Span {uid:$uid})-[:SUPPORTS]->(n:State) RETURN n.subject,n.since,n.until", p))
	}
	return [2]any{quotes, stop}
}

func TestGrounded(t *testing.T) {
	run := graph(t)
	s := record{"scope": "x", "turn": int64(5), "day": int64(100), "amount": int64(2), "factor": int64(7), "role": "S", "same": true, "clean": true, "direct": true, "ended": false, "immediate": false}
	q := citation{"é day 3.", "é ", "day 3", ".", "3"}
	a := claim{axisInput{s, "S", "A", "x", 5, false}, q, citation{"two weeks", "", "two weeks", "", "weeks"}, "Red", "Red", "start", nil}
	h := record{"scope": "x", "entity": "Red", "turn": int64(2), "day": int64(90), "stop": int64(101), "boundary": "other"}
	a.History = []record{h}
	require.Equal(t, [2]any{true, nil}, grounded(t, run, 1, a))
	h["stop"] = int64(100)
	require.Equal(t, [2]any{true, int64(114)}, grounded(t, run, 2, a))
	a.DurationQuote.Text = "two more weeks"
	require.Equal(t, [2]any{false, nil}, grounded(t, run, 3, a))
}

func TestGroundedReplay(t *testing.T) {
	dir := os.Getenv("HUG_GROUNDED")
	if dir == "" {
		t.Skip("private grounded data not selected")
	}
	raw, err := os.ReadFile(filepath.Join(dir, "claims.json"))
	require.NoError(t, err)
	var rows []claim
	require.NoError(t, json.Unmarshal(raw, &rows))
	require.NotEmpty(t, rows)
	run := graph(t)
	var out [][2]any
	for i, c := range rows {
		out = append(out, grounded(t, run, i+1, c))
	}
	data, err := json.Marshal(out)
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "grounded-cypher.json"), data, 0600))
}
