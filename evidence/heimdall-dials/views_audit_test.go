package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"regexp"
	"strings"
	"testing"
)

// Run against private Bifrost captures. Only aggregate counts and row hashes
// leave the capture directory. No expectations, answer key or external grader.
func TestCapturedViews(t *testing.T) {
	root := os.Getenv("DIAL_AUDIT")
	if root == "" {
		t.Skip("requires private Bifrost captures")
	}
	check, get, enc, rows := captureReader(t)
	inspectReport := func(d row, key, view string, m map[string]int, clauseOnly bool) {
		report := d["report"].(row)
		shaped, e := show(rows(d["final"]), rows(d["annotations"]), view)
		check(e == nil && enc(shaped) == enc(d["input"]), key)
		x, why := bind(text(d["question"]), shaped)
		if why != "" {
			check(report["withheld"] == why && report["message"] == nil, key+" withheld")
			m[view+"_"+why]++
			return
		}
		check(!clauseOnly || x.Field == "clause", key+" clause")
		check(enc(report["span"]) == enc(x) && report["checks"] == float64(2) && report["message"] == fmt.Sprintf("Reported literal %q [%q]", x.Value, x.Source), key+" citation")
		reads := d["sagaReads"].([]any)
		check(len(reads) >= 4, key+" incomplete rechecks")
		for i, r := range reads[len(reads)-4:] {
			want := d["final"]
			if i%2 == 1 {
				want = d["annotations"]
			}
			check(reflect.DeepEqual(r, want), key+" changed read")
		}
		m[view+"_emitted"]++
	}
	groups := map[string]map[string]int{}
	hashes := map[string]string{}
	addressed := map[string]bool{}
	cite := regexp.MustCompile(`\b[ura][0-9]+\b`)
	for _, dir := range []string{"beam", "police", "later", "arrival-*"} {
		paths, e := filepath.Glob(filepath.Join(root, dir, "*-saga-raw.json"))
		check(e == nil && len(paths) == 20, dir)
		m := map[string]int{}
		groups[dir] = m
		if dir == "beam" || dir == "police" {
			data := get(filepath.Join(root, dir, "import"))
			originals := map[string]string{}
			for _, v := range data["writes"].([]any) {
				w := v.(row)
				a := w["params"].(row)
				switch w["kind"] {
				case "insert":
					for key, textKey := range map[string]string{"key": "text", "replyKey": "reply"} {
						if k := text(a[key]); k != "" {
							check(originals[k] == "", "duplicate source")
							originals[k] = a[textKey].(string)
						}
					}
				case "fields":
					var xs []span
					check(json.Unmarshal([]byte(text(a["spans"])), &xs) == nil, "stored mentions")
					m["projections"]++
					if len(xs) == 0 {
						m["emptyProjections"]++
					}
					for _, x := range xs {
						original := originals[x.Source]
						check(x.Start >= 0 && x.End > x.Start && x.End <= len(original) && original[x.Start:x.End] == x.Value && x.partition(), "stored bytes")
						m["mentions"]++
						if x.Field == "clause" {
							m["clauses"]++
						}
					}
				}
			}
			m["sourceTexts"] = len(originals)
		}
		for _, path := range paths {
			key := strings.TrimSuffix(path, "-saga-raw.json")
			base := get(key + "-saga-raw")
			raw := rows(base["final"])
			check(len(raw) > 0, key)
			hashes[dir+"/"+filepath.Base(key)] = fmt.Sprintf("%x", sha256.Sum256([]byte(enc(raw))))
			m["records"] += len(raw)
			m["questions"]++
			for _, view := range []string{"raw", "fields", "both"} {
				a, b := get(key+"-saga-"+view), get(key+"-luna-"+view)
				for _, d := range []row{a, b} {
					check(d["view"] == view && d["question"] == base["question"] && reflect.DeepEqual(raw, rows(d["final"])) && d["coverage"] == "unknown", key)
					given, e := show(raw, rows(d["annotations"]), view)
					check(e == nil && enc(given) == enc(d["input"]), key+" presentation")
					expected := map[string]bool{}
					for _, hit := range rows(d["initial"]) {
						check(hit["search_method"] == "rrf_hybrid" && hit["fallback_triggered"] == false, key+" fallback")
						expected[text(hit["source"])] = true
					}
					for _, hit := range rows(d["direct"]) {
						expected[text(hit["source"])] = true
					}
					for _, v := range d["walks"].([]any) {
						w := v.(row)
						both := intersect(rows(w["guided"]), rows(w["earlier"]), rows(w["later"]))
						check(enc(both) == enc(w["both"]), key+" intersection")
						for _, id := range both {
							expected[id] = true
						}
						if d["arm"] == "saga" && view == "raw" {
							m["walks"]++
							if len(rows(w["guided"])) == 0 {
								m["emptyGuided"]++
							}
							if len(rows(w["earlier"]))+len(rows(w["later"])) == 0 {
								m["emptyOrder"]++
							}
							if len(both) == 0 {
								m["noIntersection"]++
							}
						}
					}
					for _, r := range raw {
						check(expected[text(r["source"])], key+" unexpected source")
						delete(expected, text(r["source"]))
					}
					check(len(expected) == 0, key+" missing row")
				}
				check(a["arm"] == "saga" && b["arm"] == "luna" && reflect.DeepEqual(a["input"], b["input"]), key+" mismatch")
				m[view+"_"+text(a["generation"].(row)["result"])]++
				inspectReport(a, key, view, m, false)
				allowed := map[string]bool{}
				add := func(rr []row) {
					for _, r := range rr {
						allowed[text(r["source"])] = true
						allowed[text(r["replySource"])] = true
					}
				}
				add(raw)
				if dir != "beam" {
					check(len(rows(a["direct"])) == 1 && allowed[text(rows(a["direct"])[0]["source"])], key+" named source")
				}
				turns := b["turns"].([]any)
				check(len(turns) > 0 && len(turns) <= 3, key)
				for i, v := range turns {
					turn := v.(row)
					usage := turn["usage"].(row)
					check(usage["model"] == "gpt-6-luna" && usage["status"] == "completed", key)
					m[view+"_input"] += int(usage["input"].(float64))
					m[view+"_output"] += int(usage["output"].(float64))
					if i < len(turns)-1 {
						next := turn["read"].(row)
						rr := rows(next["final"])
						input, e := show(rr, rows(next["annotations"]), view)
						check(e == nil && enc(input) == enc(next["input"]) && next["view"] == view && strings.TrimSpace(text(turn["message"])) == "READ "+text(next["question"]), key+" follow-up")
						add(rr)
						m[view+"_extra"]++
					}
				}
				msg := text(b["message"])
				check(msg != "", key+" empty")
				if strings.HasPrefix(msg, "READ ") {
					m[view+"_unfinished"]++
					continue
				}
				ids := cite.FindAllString(msg, -1)
				valid := true
				for _, id := range ids {
					if !allowed[id] {
						valid = false
					}
				}
				if !valid {
					m[view+"_unknownID"]++
				} else if len(ids) > 0 {
					m[view+"_addressed"]++
					if view == "fields" {
						addressed[dir+"/"+filepath.Base(key)] = true
					}
				}
				if dir != "beam" && cite.MatchString(text(b["question"])) {
					target := cite.FindString(text(b["question"]))
					for _, id := range ids {
						if id == target {
							m[view+"_named"]++
							break
						}
					}
				}
			}
		}
	}
	if prev := os.Getenv("DIAL_PRIOR"); prev != "" {
		b, err := os.ReadFile(prev)
		var p struct {
			Hashes    map[string]string
			Addressed map[string]bool
		}
		check(err == nil && json.Unmarshal(b, &p) == nil && len(p.Hashes) == len(hashes), "missing prior")
		for k, h := range hashes {
			if p.Hashes[k] == h {
				g, _, _ := strings.Cut(k, "/")
				groups[g]["identicalAcrossBuilds"]++
				if addressed[k] {
					groups[g]["matchedFieldsCited"]++
				}
				if p.Addressed[k] {
					groups[g]["priorMatchedFieldsCited"]++
				}
			}
		}
	}
	probes, e := filepath.Glob(filepath.Join(root, "follow", "*-luna-both.json"))
	check(e == nil && len(probes) == 1, "follow-up capture")
	probe := get(strings.TrimSuffix(probes[0], ".json"))
	forced := map[string]int{}
	groups["instructed"] = forced
	seen := map[string]bool{}
	for _, r := range rows(probe["final"]) {
		seen[text(r["source"])] = true
	}
	for _, v := range probe["turns"].([]any) {
		turn := v.(row)
		usage := turn["usage"].(row)
		check(usage["status"] == "completed" && usage["model"] == "gpt-6-luna", "probe usage")
		forced["input"] += int(usage["input"].(float64))
		forced["output"] += int(usage["output"].(float64))
		if next, ok := turn["read"].(row); ok {
			check("READ "+text(next["question"]) == text(turn["message"]) && next["view"] == "both", "probe request")
			rr := rows(next["final"])
			given, e := show(rr, rows(next["annotations"]), "both")
			check(e == nil && enc(given) == enc(next["input"]), "probe input")
			for _, r := range rr {
				if k := text(r["source"]); !seen[k] {
					seen[k] = true
					forced["additionalRows"]++
				}
			}
			forced["extra"]++
		}
	}
	if os.Getenv("DIAL_CLAUSES") == "1" {
		extra := map[string]int{}
		groups["directed"] = extra
		for _, view := range []string{"raw", "fields", "both"} {
			paths, err := filepath.Glob(filepath.Join(root, "assertions", "*-saga-"+view+".json"))
			check(err == nil && len(paths) == 20, "clause panel")
			for _, file := range paths {
				d := get(strings.TrimSuffix(file, ".json"))
				inspectReport(d, file, view, extra, true)
			}
		}
	}
	target := os.Getenv("DIAL_RESULT")
	body, err := json.MarshalIndent(row{"groups": groups, "hashes": hashes, "addressed": addressed}, "", "  ")
	check(err == nil && target != "" && os.WriteFile(target, append(body, '\n'), 0600) == nil, "save")
}

func captureReader(t *testing.T) (func(bool, string), func(string) row, func(any) string, func(any) []row) {
	check := func(ok bool, desc string) {
		t.Helper()
		if !ok {
			t.Fatal(desc)
		}
	}
	get := func(key string) row {
		var w struct {
			Choices []struct{ Message struct{ Content string } }
		}
		raw, e := os.ReadFile(key + ".http.json")
		check(e == nil && json.Unmarshal(raw, &w) == nil && len(w.Choices) == 1, key)
		b, e := os.ReadFile(key + ".json")
		var d row
		check(e == nil && w.Choices[0].Message.Content == string(b) && json.Unmarshal(b, &d) == nil, key)
		return d
	}
	enc := func(v any) string {
		b, e := json.Marshal(v)
		check(e == nil, "encode")
		var wire any
		check(json.Unmarshal(b, &wire) == nil, "normalize")
		b, e = json.Marshal(wire)
		check(e == nil, "sort keys")
		return string(b)
	}
	rows := func(v any) []row {
		if v == nil {
			return nil
		}
		var a []row
		check(json.Unmarshal([]byte(enc(v.(row)["rows"])), &a) == nil, "rows")
		return a
	}

	return check, get, enc, rows
}
