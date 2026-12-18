package epoch

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/stretchr/testify/require"
)

// Slot and turn are the compound reference supplied by the frozen shortlist.
// The gate cannot observe date values. Only its successful rows reach subtraction.
const resolutionNode = `CREATE (a:RefStart {uid:$uid,scope:$scopeA,pos:$slotA,turn:$turnA,stamp:$dayA})-[:TO_EVENT]->(b:RefEnd {uid:$uid,scope:$scopeB,pos:$slotB,turn:$turnB,stamp:$dayB})`
const references = `MATCH (a:RefStart {uid:$uid})-[:TO_EVENT]->(b:RefEnd {uid:$uid})
 WHERE a.scope = $scope AND b.scope = $scope AND a.scope <> ''
 AND a.turn > 0 AND b.turn > 0 AND a.turn <> b.turn
 AND a.pos > 0 AND a.pos <= $sizeA AND b.pos > 0 AND b.pos <= $sizeB
 AND (($lockA = true AND a.pos = 1) OR ($lockA = false AND $enabled = true AND a.pos = $voteA))
 AND (($lockB = true AND b.pos = 1) OR ($lockB = false AND $enabled = true AND b.pos = $voteB))`

func resolution(t *testing.T, run runner, uid int, r record) [2]any {
	t.Helper()
	p := params(uid, r)
	run(resolutionNode, p)
	if scalar(t, run(references+" RETURN a.turn", p)) == nil {
		return [2]any{false, nil}
	}
	return [2]any{true, scalar(t, run(references+`
 AND a.stamp > 0 AND b.stamp >= a.stamp AND b.stamp <= 3652059
 RETURN b.stamp - a.stamp AS elapsed`, p))}
}

func TestResolution(t *testing.T) {
	run := graph(t)
	x := record{
		"enabled": true, "lockA": true, "lockB": false,
		"sizeA": int64(2), "sizeB": int64(2), "voteA": int64(2), "voteB": int64(2),
		"scope": "s", "scopeA": "s", "scopeB": "s",
		"slotA": int64(1), "slotB": int64(2), "turnA": int64(5), "turnB": int64(2),
		"dayA": int64(7), "dayB": int64(13),
	}
	require.Equal(t, [2]any{true, int64(6)}, resolution(t, run, 1, x))
	i := 2
	for k, v := range (record{"slotA": int64(2), "sizeB": int64(1), "enabled": false, "scopeA": "x", "turnB": int64(5), "voteB": int64(0)}) {
		old := x[k]
		x[k] = v
		require.Equal(t, [2]any{false, nil}, resolution(t, run, i, x), k)
		x[k] = old
		i++
	}
	x["dayB"] = int64(5)
	require.Equal(t, [2]any{true, nil}, resolution(t, run, i, x))
}

func TestResolutionReplay(t *testing.T) {
	dir := os.Getenv("HUG_RESOLUTION")
	if dir == "" {
		t.Skip("private reference panel not selected")
	}
	raw, err := os.ReadFile(filepath.Join(dir, "typed.json"))
	require.NoError(t, err)
	var rows []record
	require.NoError(t, json.Unmarshal(raw, &rows))
	require.NotEmpty(t, rows)
	run := graph(t)
	run("CREATE INDEX ref_uid FOR (a:RefStart) ON (a.uid)", nil)
	var results [][2]any
	for i, r := range rows {
		results = append(results, resolution(t, run, i+1, r))
	}
	data, err := json.Marshal(results)
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "cypher.json"), data, 0600))
}
