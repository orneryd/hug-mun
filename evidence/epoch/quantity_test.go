package epoch

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/stretchr/testify/require"
)

// A number is only a proposal until a query binds both endpoints in order.
const numberNode = `CREATE (q:Quantity {uid:$uid,scope:$scope,turn:$turn,days:$days,code:$vote,cue:$sourceRole})`
const recordedNumber = `q.scope <> '' AND q.turn > 0 AND q.days > 0 AND q.days <= 6993
 AND q.cue = q.code AND q.code IN ['D','L','R','G','B']`
const signedDays = ` RETURN CASE WHEN q.code = 'R' THEN 0 - q.days ELSE q.days END AS amount`
const proposedNumber = "MATCH (q:Quantity {uid:$uid}) WHERE " + recordedNumber + signedDays
const boundNumber = `MATCH (a:Boundary)-[:FROM_ENDPOINT]->(q:Quantity {uid:$uid})-[:TO_ENDPOINT]->(b:Boundary)
 WHERE ` + recordedNumber + `
 AND q.scope = $queryScope AND q.turn <= $asOf
 AND a.key <> '' AND b.key <> '' AND a.key <> b.key AND a.key = $first AND b.key = $last
 AND (($requested = 'activity' AND q.code = 'D')
 OR ($requested = 'delay' AND q.code IN ['L','R'])
 OR ($requested = 'gap' AND q.code IN ['G','B']))` + signedDays

func quantity(t *testing.T, run runner, i int, r record) [2]any {
	t.Helper()
	p := params(i, r)
	run(numberNode, p)
	run(`MATCH (q:Quantity {uid:$uid}) CREATE (:Boundary {key:$origin})-[:FROM_ENDPOINT]->(q)`, p)
	run(`MATCH (q:Quantity {uid:$uid}) CREATE (q)-[:TO_ENDPOINT]->(:Boundary {key:$target})`, p)
	return [2]any{scalar(t, run(proposedNumber, p)), scalar(t, run(boundNumber, p))}
}

func TestTypedDays(t *testing.T) {
	run := graph(t)
	p := record{"scope": "c", "queryScope": "c", "turn": int64(1), "asOf": int64(2), "days": int64(4), "vote": "L", "sourceRole": "L", "origin": "planned", "target": "actual", "first": "planned", "last": "actual", "requested": "gap"}
	require.Equal(t, [2]any{int64(4), nil}, quantity(t, run, 1, p))
	p["requested"] = "delay"
	require.Equal(t, [2]any{int64(4), int64(4)}, quantity(t, run, 2, p))
	p["vote"], p["sourceRole"] = "R", "R"
	require.Equal(t, [2]any{int64(-4), int64(-4)}, quantity(t, run, 3, p))
	p["first"] = "other"
	require.Equal(t, [2]any{int64(-4), nil}, quantity(t, run, 4, p))
	p["vote"] = "G"
	require.Equal(t, [2]any{}, quantity(t, run, 5, p))
}

func TestQuantityReplay(t *testing.T) {
	dir := os.Getenv("HUG_QUANTITY")
	if dir == "" {
		t.Skip("private quantity records not selected")
	}
	raw, err := os.ReadFile(filepath.Join(dir, "typed.json"))
	require.NoError(t, err)
	var rows []record
	require.NoError(t, json.Unmarshal(raw, &rows))
	require.NotEmpty(t, rows)
	run := graph(t)
	run("CREATE INDEX quantity_key FOR (q:Quantity) ON (q.uid)", nil)
	var results [][2]any
	for i, r := range rows {
		results = append(results, quantity(t, run, i+1, r))
	}
	data, err := json.Marshal(results)
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "cypher.json"), data, 0600))
}
