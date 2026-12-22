package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"testing"
)

type evidenceRead struct {
	Scope                      string
	Index                      int
	Question                   string
	Base, First, Follow, Focus []string
	History                    int
	Opened                     bool
	Lexical                    []string `json:",omitempty"`
}

func readData(t *testing.T, path string, dest any) {
	t.Helper()
	raw, e := os.ReadFile(path)
	if e != nil {
		t.Fatal(e)
	}
	if e = json.Unmarshal(raw, dest); e != nil {
		t.Fatal(path, e)
	}
}
func saveData(t *testing.T, path string, data any) {
	t.Helper()
	b, e := json.MarshalIndent(data, "", "  ")
	if e != nil {
		t.Fatal(e)
	}
	if e = os.WriteFile(path, append(b, '\n'), 0600); e != nil {
		t.Fatal(e)
	}
}
func messageOrder(rows []row) []string {
	var ids []string
	for _, r := range rows {
		ids = append(ids, text(r["source"]))
		if id := text(r["replySource"]); id != "" {
			ids = append(ids, id)
		}
	}
	return ids
}

type body struct{ ID, Text string }
type earlierGraph struct {
	Reports, Replies []body
	Pairs            [][2]string
	Reads            []struct {
		Text string
		Base []string
	}
}
type priorWalk struct {
	Pairs [][2]string
	Reads []struct{ Direct, Guided []string }
}

func materialize(t *testing.T, in earlierGraph) (map[string]row, map[string][]account, map[string]string) {
	byID := map[string]row{}
	hist := map[string][]account{}
	hashes := map[string]string{}
	for _, r := range in.Reports {
		n, e := strconv.Atoi(r.ID[1:])
		if e != nil || byID[r.ID] != nil {
			t.Fatal("bad address")
		}
		hashes[r.ID] = fmt.Sprintf("%x", sha256.Sum256([]byte(r.Text)))
		rec := row{"source": r.ID, "seq": n, "quote": r.Text, "speaker": "user"}
		byID[r.ID] = rec
		if a, ok := accountOf(rec); ok {
			a = resolve(a, hist[a.Slot])
			hist[a.Slot] = append(hist[a.Slot], a)
		}
	}
	for i, a := range in.Replies {
		p := in.Pairs[i]
		parent := byID[p[0]]
		if parent == nil || p[1] != a.ID || parent["replySource"] != nil || byID[a.ID] != nil {
			t.Fatal("unexpected reply")
		}
		parent["replySource"], parent["reply"] = a.ID, a.Text
		byID[a.ID] = parent
		hashes[a.ID] = fmt.Sprintf("%x", sha256.Sum256([]byte(a.Text)))
	}
	return byID, hist, hashes
}
func rankedRows(t *testing.T, byID map[string]row, lists ...[]string) []row {
	seen := map[string]bool{}
	var rows []row
	for _, ids := range lists {
		for _, id := range ids {
			r := byID[id]
			if r == nil {
				t.Fatal("missing ranked source", id)
			}
			parent := text(r["source"])
			if !seen[parent] {
				rows = append(rows, r)
				seen[parent] = true
			}
		}
	}
	return rows
}

// Replay previously measured native candidates. This method never runs
// inference, accepts benchmark annotations, or claims a fresh database query.
func TestPlanCorpus(t *testing.T) {
	root := os.Getenv("DIAL_FROZEN")
	if root == "" {
		t.Skip("requires frozen NornicDB exports")
	}
	t.Setenv("DIAL_PLANS", "1")
	out := os.Getenv("DIAL_DELIVERIES")
	if out == "" {
		t.Fatal("output directory")
	}
	files, e := filepath.Glob(filepath.Join(root, "queries", "*-[0-9][0-9].json"))
	if e != nil {
		t.Fatal(e)
	}
	var reads []evidenceRead
	totals := map[string]int{}
	// Diagnostic wording only. Never supplies a retrieval key or a label.
	cues := map[string]*regexp.Regexp{
		"reschedule":   regexp.MustCompile(`(?i)\b(?:reschedul(?:e|ed|ing)|postpon(?:e|ed|ing)|push(?:ed)? back)\b`),
		"correction":   regexp.MustCompile(`(?i)\b(?:correction|i meant|i was wrong|i misspoke)\b`),
		"availability": regexp.MustCompile(`(?i)\b(?:i am|i'm|i’m|i will be) (?:free|available) (?:on|at|from|after)\b`),
	}
	for _, file := range files {
		name := strings.TrimSuffix(filepath.Base(file), ".json")
		if strings.HasPrefix(name, "fiction") {
			continue
		}
		var in earlierGraph
		var walks priorWalk
		readData(t, file, &in)
		readData(t, filepath.Join(root, "walks", name+".json"), &walks)
		if digest(in.Pairs) != digest(walks.Pairs) || len(in.Reads) != 20 || len(walks.Reads) != 20 {
			t.Fatal(name)
		}
		byID, hist, hashes := materialize(t, in)
		var idx parseIndex
		if prior := os.Getenv("DIAL_PRIOR_PARSE"); prior != "" {
			idx = frozenParses(t, prior, name, in, totals)
		}
		totals["userReports"] += len(in.Reports)
		for _, v := range in.Reports {
			for name, re := range cues {
				if re.MatchString(v.Text) {
					totals["cue_"+name]++
				}
			}
		}
		saveData(t, filepath.Join(out, name+".json"), hashes)
		for _, h := range hist {
			for _, a := range h {
				totals["role_"+a.Role]++
				if a.Change != "" {
					totals["change_"+a.Change]++
				}
			}
		}
		for i, q := range in.Reads {
			w := walks.Reads[i]
			if len(w.Guided) == 0 {
				totals["emptyGuided"]++
			}
			base := rankedRows(t, byID, q.Base, w.Direct, w.Guided)
			slots := requestedSlots(q.Text, base)
			var links []contest
			var ids []string
			for _, slot := range slots {
				group := classify(hist[slot])
				if group.State != "" {
					links = append(links, group)
				}
				for _, a := range hist[slot] {
					ids = append(ids, a.ID)
				}
			}
			more := rankedRows(t, byID, ids)
			sort.Slice(more, func(i, j int) bool { return more[i]["seq"].(int) < more[j]["seq"].(int) })
			all, e := extend(base, more)
			if e != nil {
				t.Fatal(e)
			}
			focus := focusIDs(q.Text, links)
			first := prioritize(all, focus)
			var lexical []string
			if idx.records != nil {
				base = first
				bank, e := readBank()
				if e != nil {
					t.Fatal(e)
				}
				query, e := bank.parse("question", strings.TrimSpace(q.Text))
				if e != nil {
					t.Fatal(e)
				}
				if len(query.Predicates) > 0 {
					totals["parsedQuestions"]++
				}
				lex, syn := idx.rankMore(query, first, os.Getenv("DIAL_PROTECT_REPLAY") == "1")
				if len(lex) != len(syn) {
					t.Fatal(name, i)
				}
				if digest(lex) != digest(syn) {
					totals["differentOrder"]++
				}
				left, e := extend(first, rankedRows(t, byID, lex))
				if e != nil {
					t.Fatal(e)
				}
				lexical = messageOrder(left)
				first, e = extend(first, rankedRows(t, byID, syn))
				if e != nil {
					t.Fatal(e)
				}
			}
			reads = append(reads, evidenceRead{name, i, q.Text, messageOrder(base), messageOrder(first), nil, focus, len(byID), len(slots) > 0, lexical})
		}
	}
	if len(reads) != 2000 {
		t.Fatal(len(reads))
	}
	saveData(t, filepath.Join(out, "frozen.json"), reads)
	saveData(t, filepath.Join(out, "intake.json"), totals)
}

func TestPlanLive(t *testing.T) {
	root := os.Getenv("DIAL_PLAN_AUDIT")
	if root == "" {
		t.Skip("requires live captures")
	}
	t.Setenv("DIAL_CLAUSES", "1")
	t.Setenv("DIAL_PLANS", "1")
	check, get, enc, rows := captureReader(t)
	var reads []evidenceRead
	counts := map[string]int{}
	for _, name := range []string{"controls", "beam", "witnesses", "arrival-*", "later", "police"} {
		files, e := filepath.Glob(filepath.Join(root, name, "*-plans-both.json"))
		want := 20
		if name == "controls" {
			want = 9
		}
		if name == "witnesses" {
			want = 2
		}
		check(e == nil && len(files) == want, name)
		for _, path := range files {
			k := strings.TrimSuffix(path, ".json")
			r := get(k)
			parts := strings.Split(filepath.Base(k), "-")
			i, e := strconv.Atoi(parts[1])
			check(e == nil, k)
			q := text(r["question"])
			scope := target(q)
			load := func(v row) []row {
				x, e := show(rows(v["final"]), rows(v["annotations"]), "both")
				check(e == nil && enc(x) == enc(v["input"]), k+" fields")
				if v["initial"] != nil {
					counts["searches"]++
					for _, hit := range rows(v["initial"]) {
						check(hit["search_method"] == "rrf_hybrid" && hit["fallback_triggered"] == false, k+" fallback")
					}
					for _, raw := range v["walks"].([]any) {
						w := raw.(row)
						g, b, f := rows(w["guided"]), rows(w["earlier"]), rows(w["later"])
						check(enc(intersect(g, b, f)) == enc(w["both"]), k+" intersection")
						counts["walks"]++
						if len(g) == 0 {
							counts["emptyGuided"]++
						}
						if len(b)+len(f) == 0 {
							counts["emptyOrder"]++
						}
						if len(intersect(g, b, f)) == 0 {
							counts["emptyIntersection"]++
						}
					}
				}
				return x
			}
			base := scopedRows(load(r), scope)
			linked := base
			var groups []contest
			slots := requestedSlots(q, base)
			check(enc(r["trace"]) == enc(r["rechecked"]), k+" unstable roles")
			if len(slots) > 0 {
				tr := r["trace"].(row)
				more := load(tr)
				check(enc(slots) == enc(tr["index"].(row)["params"].(row)["slots"]), k+" slots")
				groups, e = checkAccounts(rows(tr["index"]), more, true)
				check(e == nil, k+" admission")
				linked, e = extend(base, more)
				check(e == nil, k+" linked")
			} else {
				check(r["trace"] == nil, k)
			}
			focus := focusIDs(q, groups)
			first := prioritize(linked, focus)
			var lexical []string
			detail, parsed := r["syntax"].(row)
			check(parsed == (os.Getenv("DIAL_PARSE_FILE") != ""), k+" parser configuration")
			if parsed {
				base = first
				lexical, first = verifySyntax(t, k, detail, first, get(filepath.Join(filepath.Dir(path), "import")), q, load)
			}
			check(enc(first) == enc(r["firstRows"]) && enc(focus) == enc(r["focus"]) && enc(groups) == enc(r["groups"]) && r["firstHash"] == digest(annotate(first, groups)), k+" before generation")
			final := first
			if extra, ok := r["extra"].(row); ok {
				final, e = extend(first, scopedRows(load(extra), scope))
				check(e == nil, k+" follow")
				counts["additionalReads"]++
			}
			check(enc(final) == enc(r["finalRows"]) && unchanged(final, load(r["fresh"].(row))), k+" fresh")
			if scope != "" {
				check(len(final) == 1 && text(final[0]["source"]) == scope, k+" cross-report")
			}
			hash := text(r["logHash"])
			check(len(hash) == 64 && filepath.Base(hash) == hash, k)
			var log map[string]attempt
			readData(t, filepath.Join(root, "drafts", hash+".json"), &log)
			check(digest(log) == hash && len(log) == len(r["usage"].(row)), k+" attempt")
			for key, a := range log {
				u := a.Usage
				check(enc(u) == enc(r["usage"].(row)[key]) && u["model"] == "gpt-6-luna" && u["effort"] == "medium", k+" reader")
				counts["calls"]++
				for _, f := range []string{"input", "output", "reasoning"} {
					n, e := number(u[f])
					check(e == nil, k)
					counts[f] += n
					if f == "reasoning" && n > 0 {
						counts["positive"]++
					}
				}
				if u["status"] != "completed" {
					counts["incomplete"]++
				}
			}
			history := 0
			for _, w := range get(filepath.Join(filepath.Dir(path), "import"))["writes"].([]any) {
				if z := w.(row); z["kind"] == "insert" {
					history++
					if text(z["params"].(row)["replyKey"]) != "" {
						history++
					}
				}
			}
			reads = append(reads, evidenceRead{name, i, q, messageOrder(base), messageOrder(first), messageOrder(final), focus, history, len(slots) > 0, lexical})
		}
	}
	saveData(t, filepath.Join(root, "live.json"), reads)
	saveData(t, filepath.Join(root, "usage.json"), counts)
}
