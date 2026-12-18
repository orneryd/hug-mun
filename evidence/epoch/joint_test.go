package epoch

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/stretchr/testify/require"
)

// Half-open offsets are measured in Unicode code points in the original report.
const newJoint = `CREATE (a:AssertionStart {uid:$uid,scope:$scopeA,turn:$turnA,lo:$loA,hi:$hiA,n:$lenA,slot:$slotA,stamp:$dayA})
 -[:PAIR_CANDIDATE]->(b:AssertionEnd {uid:$uid,scope:$scopeB,turn:$turnB,lo:$loB,hi:$hiB,n:$lenB,slot:$slotB,stamp:$dayB})`
const jointWhere = `MATCH (a:AssertionStart {uid:$uid})-[:PAIR_CANDIDATE]->(b:AssertionEnd {uid:$uid})
 WHERE a.scope <> '' AND a.scope = $scope AND b.scope = $scope AND a.turn > 0 AND b.turn > 0
 AND a.lo >= 0 AND a.lo < a.hi AND a.hi <= a.n AND b.lo >= 0 AND b.lo < b.hi AND b.hi <= b.n
 AND $distinctText = true AND a.slot = b.slot AND a.slot > 0 AND a.slot <= $size
 AND (($locked = true AND a.slot = 1) OR ($locked = false AND a.slot = $vote))
 AND (a.turn <> b.turn OR ($withinTurn = true AND a.n = b.n AND (a.hi <= b.lo OR b.hi <= a.lo)))`

func jointDecision(t *testing.T, run runner, id int, row record) [2]any {
	t.Helper()
	p := params(id, row)
	run(newJoint, p)
	if scalar(t, run(jointWhere+" RETURN a.turn", p)) == nil {
		return [2]any{false, nil}
	}
	return [2]any{true, scalar(t, run(jointWhere+`
 AND a.stamp > 0 AND a.stamp <= b.stamp AND b.stamp <= 3652059
 RETURN b.stamp - a.stamp AS days`, p))}
}

func TestJointAssertions(t *testing.T) {
	run := graph(t)
	x := record{"scope": "s", "scopeA": "s", "scopeB": "s", "locked": false, "withinTurn": true, "distinctText": true,
		"size": int64(2), "vote": int64(2), "slotA": int64(2), "slotB": int64(2), "turnA": int64(1), "turnB": int64(1),
		"loA": int64(4), "hiA": int64(8), "lenA": int64(8), "loB": int64(0), "hiB": int64(4), "lenB": int64(8),
		"dayA": int64(7), "dayB": int64(12)}
	require.Equal(t, [2]any{true, int64(5)}, jointDecision(t, run, 0, x))
	for i, c := range []struct {
		key   string
		value any
	}{
		{"withinTurn", false}, {"locked", true}, {"scopeB", "other"}, {"lenA", int64(7)}, {"hiB", int64(5)},
		{"slotB", int64(1)}, {"vote", int64(0)}, {"distinctText", false},
	} {
		old := x[c.key]
		x[c.key] = c.value
		require.Equal(t, [2]any{false, nil}, jointDecision(t, run, i+1, x), c.key)
		x[c.key] = old
	}
	x["dayB"] = int64(6)
	require.Equal(t, [2]any{true, nil}, jointDecision(t, run, 10, x))
}

func TestJointReplay(t *testing.T) {
	dir := os.Getenv("HUG_JOINT")
	if dir == "" {
		t.Skip("private joint records not selected")
	}
	raw, err := os.ReadFile(filepath.Join(dir, "typed.json"))
	require.NoError(t, err)
	var rows []record
	require.NoError(t, json.Unmarshal(raw, &rows))
	require.NotEmpty(t, rows)
	run := graph(t)
	run("CREATE INDEX assertion_uid FOR (a:AssertionStart) ON (a.uid)", nil)
	var results [][2]any
	for i, r := range rows {
		results = append(results, jointDecision(t, run, i+1, r))
	}
	data, err := json.Marshal(results)
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "cypher.json"), data, 0600))
}
