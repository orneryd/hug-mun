package epoch

import (
	"encoding/json"
	"os"
	"path/filepath"
	"testing"

	"github.com/stretchr/testify/require"
)

// Each candidate has its own path. Position is in conversation order, not event time.
func neighborDay(t *testing.T, run runner, id int, x record) any {
	t.Helper()
	p := params(id, x)
	a, b := p["event"].(int64), p["source"].(int64)
	rel, step := "NEXT_ASSERTION", int64(1)
	if b < a {
		rel, step = "PREV_ASSERTION", -1
	}
	path := "(a:ReportPart {uid:$uid,scope:$scope,pos:$event})"
	match := "(a:ReportPart {uid:$uid})"
	guard := "a.pos = d.pos"
	switch x["kind"] {
	case "near":
		if b == a || (b-a)*step > 2 {
			return nil
		}
		for i := a + step; ; i += step {
			v, key := "z", "source"
			if i != b {
				v, key = "m", "middle"
				p[key] = i
			}
			edge := "-[:" + rel + "]->(" + v + ":ReportPart"
			path += edge + " {uid:$uid,scope:$scope,pos:$" + key + "})"
			match += edge + ")"
			if i == b {
				break
			}
		}
		guard = "z.pos = d.pos AND z.scope = a.scope AND (d.pos - a.pos) * $step IN [1,2]"
		p["step"] = step
	case "far":
		path += "-[:RELATED_MENTION]->(z:ReportPart {uid:$uid,scope:$scope,pos:$source})"
		match += "-[:RELATED_MENTION]->(z:ReportPart)"
		guard = "z.pos = d.pos AND z.scope = a.scope AND (d.pos - a.pos) * $step > 2"
		p["step"] = step
	case "self":
	default:
		return nil
	}
	run("CREATE "+path+"-[:MENTIONS]->(d:DateEvidence {scope:$sourceScope,pos:$source,day:$day,vote:$vote})", p)
	return scalar(t, run("MATCH "+match+`-[:MENTIONS]->(d:DateEvidence)
 WHERE a.scope <> '' AND a.scope = d.scope AND a.pos > 0 AND d.pos > 0
 AND $witness = true AND $clean = true AND d.vote = $want AND d.vote IN ['A','P']
 AND d.day > 0 AND d.day <= 3652059 AND `+guard+" RETURN d.day", p))
}

func TestNeighborRental(t *testing.T) {
	run := graph(t)
	x := record{"event": int64(2), "source": int64(3), "scope": "rental", "sourceScope": "rental", "day": int64(738951), "vote": "A", "want": "A", "clean": true, "witness": true, "kind": "near"}
	b := neighborDay(t, run, 1, x)
	require.Equal(t, int64(738951), b)
	r := record{"scope": "rental", "scopeA": "rental", "scopeB": "rental", "locked": true, "withinTurn": true, "distinctText": true, "size": int64(1), "vote": int64(0), "slotA": int64(1), "slotB": int64(1), "turnA": int64(1), "turnB": int64(2), "loA": int64(0), "hiA": int64(44), "lenA": int64(44), "loB": int64(0), "hiB": int64(28), "lenB": int64(28), "dayA": int64(738946), "dayB": b}
	require.Equal(t, [2]any{true, int64(5)}, jointDecision(t, run, 1, r))
	x["event"] = int64(5)
	require.Equal(t, b, neighborDay(t, run, 2, x))
	x["vote"] = "R"
	require.Nil(t, neighborDay(t, run, 3, x))
	x["vote"] = "A"
	x["sourceScope"] = "other"
	require.Nil(t, neighborDay(t, run, 4, x))
}

func TestNeighborReplay(t *testing.T) {
	dir := os.Getenv("HUG_NEIGHBOR")
	if dir == "" {
		t.Skip("private date paths not selected")
	}
	raw, err := os.ReadFile(filepath.Join(dir, "votes.json"))
	require.NoError(t, err)
	var groups []struct{ Rows []record }
	require.NoError(t, json.Unmarshal(raw, &groups))
	require.NotEmpty(t, groups)
	run := graph(t)
	run("CREATE INDEX report_uid FOR (a:ReportPart) ON (a.uid)", nil)
	var out []any
	for _, g := range groups {
		for _, x := range g.Rows {
			out = append(out, neighborDay(t, run, len(out)+1, x))
		}
	}
	data, err := json.Marshal(out)
	require.NoError(t, err)
	require.NoError(t, os.WriteFile(filepath.Join(dir, "paths.json"), data, 0600))
}
