package main

import (
	"bytes"
	"encoding/json"
	"github.com/stretchr/testify/require"
	"testing"
)

func TestExpandChargesEachMessageOnce(t *testing.T) {
	for _, k := range []int{0, 1, 2, 3, 4} {
		hits := []string{"a", "b", "c", "d"}
		want := []string{"a", "c", "b", "d"}
		require.ElementsMatch(t, want[:k], expand(hits, map[string]string{"a": "c"}, k))
		if k > 0 {
			require.Equal(t, want[:k], expand(hits, map[string]string{"a": "c"}, k))
		}
	}
}

func TestScopedRetrieval(t *testing.T) {
	// A more repetitive occurrence of the search term in a different
	// conversation must never appear, including through a linked reply.
	data := corpus{
		Items: []item{
			{ID: "a", Scope: "ThreadA", Text: "sailing", Stem: "sail", Vec: []float32{1, 0, 0}},
			{ID: "b", Scope: "ThreadA", Text: "weather", Stem: "weather", Parent: "a", Vec: []float32{0, 1, 0}},
			{ID: "c", Scope: "ThreadB", Text: "sailing sailing", Stem: "sail sail", Vec: []float32{1, 0, 0}},
		},
		Queries: []item{{Scope: "ThreadA", KW: "sailing", Stem: "sail", Vec: []float32{1, 0, 0}}},
	}
	var out []ranking
	var in, results bytes.Buffer
	require.NoError(t, json.NewEncoder(&in).Encode(data))
	compare(t.Context(), &in, &results)
	require.NoError(t, json.NewDecoder(&results).Decode(&out))
	require.Len(t, out, 1)
	for _, prefix := range []string{"", "porter-"} {
		require.Equal(t, []string{"a"}, out[0][prefix+"keyword-10"])
		require.Equal(t, []string{"a", "b"}, out[0]["linked-"+prefix+"keyword-10"])
		require.Contains(t, out[0][prefix+"hybrid-10"], "a")
	}
	require.Contains(t, out[0]["vector-10"], "a")
	for _, ids := range out[0] {
		require.NotContains(t, ids, "c")
	}
	data.Items[1].Parent = "c"
	require.PanicsWithValue(t, "invalid reply", func() { run(t.Context(), data, out, false) })
}

func TestRejectIncompleteInput(t *testing.T) {
	for _, raw := range []string{"{", "{}", "{\"items\":[{\"id\":\"incomplete\"}]}"} {
		require.Panics(t, func() { compare(t.Context(), bytes.NewBufferString(raw), new(bytes.Buffer)) })
	}
}

// The same input contract must support a keyword-only store. A missing scope
// must not accidentally turn a query into a search across conversations.
func TestKeywordOnlyAndEmptyScope(t *testing.T) {
	data := corpus{Items: []item{{ID: "one", Scope: "Example", Text: "bicycles", Stem: "bicycl"}}, Queries: []item{{Scope: "Example", KW: "bicycles", Stem: "bicycl"}}}
	out := []ranking{{}}
	run(t.Context(), data, out, false)
	require.Equal(t, ranking{"keyword-10": {"one"}, "keyword-40": {"one"}}, out[0])
	data.Queries[0].Scope = ""
	require.PanicsWithValue(t, "bad query", func() { run(t.Context(), data, out, false) })
}

func TestSectionDepth(t *testing.T) {
	d := corpus{
		Items: []item{
			{ID: "a", Scope: "A", Section: "A1", Text: "water", Stem: "water", Vec: []float32{1, 0}},
			{ID: "b", Scope: "A", Section: "A2", Text: "water", Stem: "water", Vec: []float32{0, 1}},
			{ID: "c", Scope: "B", Section: "B1", Text: "water", Stem: "water", Vec: []float32{0, 1}},
		},
		Queries: []item{
			{Scope: "A", Depth: 2, Stem: "water", Vec: []float32{0, 1}},
			{Scope: "A", Section: "A1", Depth: 1, Stem: "water", Vec: []float32{0.5, 1}},
			{Scope: "A", Section: "A2", Depth: 1, Stem: "water", Vec: []float32{0.5, 1}},
		},
	}
	var in, buf bytes.Buffer
	require.NoError(t, json.NewEncoder(&in).Encode(d))
	compare(t.Context(), &in, &buf)
	var out []ranking
	require.NoError(t, json.NewDecoder(&buf).Decode(&out))
	require.Len(t, out, 3)
	require.ElementsMatch(t, []string{"a", "b"}, out[0]["porter-keyword-2"])
	for i, id := range []string{"a", "b"} {
		require.Len(t, out[i+1], 3)
		for _, key := range []string{"vector-1", "porter-keyword-1", "porter-hybrid-1"} {
			require.Equal(t, []string{id}, out[i+1][key], key)
		}
	}
}

func TestSectionRejectsLinkedReplyAcrossSections(t *testing.T) {
	d := corpus{Items: []item{
		{ID: "a", Scope: "Thread", Section: "First", Text: "water"},
		{ID: "b", Scope: "Thread", Section: "Second", Text: "sun", Parent: "a"},
	}, Queries: []item{{Scope: "Thread", Section: "First", KW: "water"}}}
	require.PanicsWithValue(t, "invalid reply", func() { run(t.Context(), d, []ranking{{}}, false) })
}
