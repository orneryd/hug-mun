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
