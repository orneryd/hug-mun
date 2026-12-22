package main

import (
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"sort"
	"strings"
	"sync"
)

// The sidecar contains only the output of the existing action-rows extractor,
// keyed by SHA-256 of original UTF-8 text. spaCy uses character offsets.
type parseBank map[string]json.RawMessage

var readBank = sync.OnceValues(func() (parseBank, error) {
	v := parseBank{}
	data, e := os.ReadFile(os.Getenv("DIAL_PARSE_FILE"))
	if e != nil {
		return nil, e
	}
	e = json.Unmarshal(data, &v)
	return v, e
})

func (b parseBank) parse(id, txt string) (parseRecord, error) {
	return decodeParse(id, txt, b[fmt.Sprintf("%x", sha256.Sum256([]byte(txt)))])
}

type predicate struct {
	Start, End, Head, Stop    int
	Lemma, Actor, Object, Use string
	Flags                     []string
}
type parseRecord struct {
	ID         string
	Words      []string
	Predicates []predicate
}

func decodeParse(id, txt string, data json.RawMessage) (parseRecord, error) {
	r := parseRecord{ID: id, Words: terms(txt)}
	var frames [][]json.RawMessage
	if json.Unmarshal(data, &frames) != nil || frames == nil {
		return r, errors.New("no verified parse")
	}
	runes := []rune(txt)
	span := func(pair []int) (string, bool) {
		if len(pair) == 0 {
			return "", true
		}
		if len(pair) != 2 || pair[0] < 0 || pair[0] >= pair[1] || pair[1] > len(runes) {
			return "", false
		}
		return string(runes[pair[0]:pair[1]]), true
	}
	for _, frame := range frames {
		var p predicate
		var who, what []int
		fields := []any{&p.Start, &p.End, &p.Head, &p.Stop, &p.Lemma, &who, &what, &p.Flags}
		if len(frame) != len(fields) {
			return r, errors.New("unexpected parser shape")
		}
		for i, dest := range fields {
			if json.Unmarshal(frame[i], dest) != nil {
				return r, errors.New("invalid dependency")
			}
		}
		var ok, ok2 bool
		p.Actor, ok = span(who)
		p.Object, ok2 = span(what)
		if !ok || !ok2 || p.Start < 0 || p.Start > p.Head || p.Head >= p.Stop || p.Stop > p.End || p.End > len(runes) || p.Lemma == "" {
			return r, errors.New("unbound predicate")
		}
		switch p.Lemma {
		case "reschedule", "postpone":
			p.Use = "schedule change candidate"
		case "correct", "revise", "amend":
			p.Use = "correction candidate"
		case "plan", "intend", "schedule", "arrange":
			p.Use = "intention candidate"
		case "visit", "attend", "meet", "arrive", "finish", "complete":
			p.Use = "event mention"
		}
		r.Predicates = append(r.Predicates, p)
	}
	return r, nil
}

// These are retrieval features only. Preserve words and all grammar flags,
// including a question or denial, even when a tense cannot be assigned.
func (r parseRecord) features() map[string]bool {
	result := map[string]bool{}
	for _, w := range r.Words {
		result["w/"+w] = true
	}
	for _, p := range r.Predicates {
		lemma := strings.ToLower(p.Lemma)
		result["v/"+lemma] = true
		if p.Use != "" {
			result["role/"+p.Use] = true
		}
		for prefix, arg := range map[string]string{"a/": p.Actor, "o/": p.Object} {
			arg = strings.ToLower(arg)
			if len([]rune(arg)) >= 3 {
				result[prefix+arg] = true
				result["p/"+lemma+"/"+arg] = true
			}
		}
	}
	return result
}

type posting struct {
	index    int
	features map[string]bool
}
type parseIndex struct {
	records []parseRecord
	freq    map[string]int
	docs    []posting
}

func indexParses(records []parseRecord) parseIndex {
	b := parseIndex{records: records, freq: map[string]int{}}
	for i, r := range records {
		features := r.features()
		b.docs = append(b.docs, posting{i, features})
		for k := range features {
			b.freq[k]++
		}
	}
	return b
}

// Parallel arms use identical whole-exchange capacity. Integer sums and
// address tie breaks keep selection stable across map iteration orders.
func (b parseIndex) selectMore(q parseRecord, initial []row) ([]string, []string) {
	return b.rankMore(q, initial, false)
}

func (b parseIndex) rankMore(q parseRecord, initial []row, protect bool) ([]string, []string) {
	type hit struct {
		ID    string
		score int
	}
	present := map[string]bool{}
	for _, r := range initial {
		present[text(r["source"])] = true
	}
	var lexical, parsed []hit
	request := q.features()
	for _, doc := range b.docs {
		id := b.records[doc.index].ID
		if present[id] {
			continue
		}
		words, roles := 0, 0
		for k := range request {
			if doc.features[k] {
				weight := 1000 * (len(b.docs) + 1) / (b.freq[k] + 1 + len(b.docs)/25)
				if strings.HasPrefix(k, "w/") {
					words += weight
				} else {
					roles += weight
				}
			}
		}
		if words > 0 {
			lexical = append(lexical, hit{id, words})
		}
		if words+roles > 0 {
			parsed = append(parsed, hit{id, words + roles})
		}
	}
	n := min(12, len(lexical), len(parsed))
	choose := func(h []hit, count int) []string {
		sort.Slice(h, func(i, j int) bool {
			if h[i].score == h[j].score {
				return h[i].ID < h[j].ID
			}
			return h[i].score > h[j].score
		})
		var out []string
		for _, v := range h[:count] {
			out = append(out, v.ID)
		}
		return out
	}
	left, right := choose(lexical, n), choose(parsed, n)
	if !protect {
		return left, right
	}
	prefix := map[string]bool{}
	for _, id := range left {
		prefix[id] = true
	}
	both := append([]string(nil), left...)
	for _, id := range right {
		if !prefix[id] && len(both) < len(lexical) {
			both = append(both, id)
		}
	}
	for _, v := range lexical[n:len(both)] {
		left = append(left, v.ID)
	}
	return left, both
}
