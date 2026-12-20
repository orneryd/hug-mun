package main

import (
	"bytes"
	"encoding/json"
	"strings"
	"testing"
)

func TestParameters(t *testing.T) {
	v := map[string]any{"v": []any{map[string]any{"p": json.Number("9007199254740993")}, json.Number("1.25"), nil}}
	if err := normalize(v); err != nil {
		t.Fatal(err)
	}
	a := v["v"].([]any)
	if a[0].(map[string]any)["p"] != int64(9007199254740993) || a[1] != 1.25 || a[2] != nil {
		t.Fatal(a)
	}
	if _, err := scalar([]any{json.Number("9223372036854775808")}); err == nil {
		t.Fatal("overflow accepted")
	}
}

func TestProbeRoundTrip(t *testing.T) {
	var out bytes.Buffer
	err := run(strings.NewReader(`{"query":"UNWIND $rows AS r RETURN r.n ORDER BY r.n LIMIT $k","params":{"rows":[{"n":9},{"n":2}],"k":1}}
{"mark":"earlier"}
{"query":"RETURN 4"}
{"query":"not valid"}
{"query":"RETURN 3"}
`), &out)
	if err != nil {
		t.Fatal(err)
	}
	var got [5]response
	dec := json.NewDecoder(&out)
	for i := range got {
		if err := dec.Decode(&got[i]); err != nil {
			t.Fatal(err)
		}
	}
	if got[0].Rows[0][0] != float64(2) || got[1].Error != "" || got[2].Rows[0][0] != float64(4) || got[3].Error == "" || got[4].Rows[0][0] != float64(3) {
		t.Fatal(got)
	}
}

func TestBadMarks(t *testing.T) {
	for _, q := range []string{`{"mark":"a"}{"mark":"a"}`, `{"asof":"missing","query":"RETURN 1"}`, `{"unknown":true}`} {
		if err := execute(t.Context(), nil, strings.NewReader(q), &bytes.Buffer{}); err == nil {
			t.Fatal(q)
		}
	}
}

func TestAttentionImport(t *testing.T) {
	var in, out bytes.Buffer
	enc := json.NewEncoder(&in)
	write := func(v any) {
		t.Helper()
		if err := enc.Encode(v); err != nil {
			t.Fatal(err)
		}
	}
	write(request{Begin: true})
	var rows []map[string]any
	for i := range 9 {
		rows = append(rows, map[string]any{"i": i, "x": []json.Number{"1.0", "-1.0", "0.0"}})
	}
	// JSON integers have distinct types in this client. Preserve float tokens.

	write(request{Query: "UNWIND $rows AS r CREATE (a:IndexAction {ordinal:r.i,frame:r.x})-[:INDEX_SUPPORT]->(:IndexSource {ordinal:r.i}) RETURN count(a)", Params: map[string]any{"rows": rows}})
	draws := make([][]int, 9)
	for i := range draws {
		draws[i] = []int{0}
		for j := range 8 {
			draws[i] = append(draws[i], (i+j+1)%9)
		}
	}
	weights := make([]float64, 19)
	weights[18] = 1
	write(map[string]any{"fit_attention": map[string]any{"count": 9, "initial": weights, "draws": draws}})
	write(request{Index: true, Params: map[string]any{"i": 1}, Query: "RETURN $adapted"})
	if err := run(&in, &out); err != nil {
		t.Fatal(err)
	}
	dec := json.NewDecoder(&out)
	var got [4]response
	for i := range got {
		if err := dec.Decode(&got[i]); err != nil || got[i].Error != "" {
			t.Fatal(i, err, got[i].Error)
		}
	}
	row := got[2].Rows[0]
	if row[0] != 18.0 || row[1] != 9.0 || row[2] != 9.0 || row[3] != 9.0 {
		t.Fatal(row)
	}
	p := got[3].Rows[0][0].([]any)
	if p[18] != row[4].([]any)[18] || p[18].(float64) >= 1 || p[18].(float64) <= 0 {
		t.Fatal(p)
	}
}
