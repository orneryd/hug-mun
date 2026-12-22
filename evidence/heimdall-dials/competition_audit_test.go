package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// TestAccountCaptures independently rejoins each private response and its
// model attempts. Only group counts and exposed case numbers are published.
func TestAccountCaptures(t *testing.T) {
	root := os.Getenv("DIAL_ACCOUNT_AUDIT")
	if root == "" {
		t.Skip("requires private Bifrost captures")
	}
	t.Setenv("DIAL_REVISED", "1")
	t.Setenv("DIAL_CLAUSES", "1")
	check, get, enc, rows := captureReader(t)
	counts := map[string]map[string]int{}
	var cases []row
	groups := []string{"controls", "beam", "witnesses", "arrival-*", "later", "police"}
	if os.Getenv("DIAL_ORDER_CHECK") == "1" {
		groups = append(groups, "repeat-controls", "repeat-beam", "repeat-witnesses")
	}
	for _, group := range groups {
		repeat := strings.HasPrefix(group, "repeat-")
		m := map[string]int{}
		counts[group] = m
		want := 20
		switch group {
		case "repeat-controls":
			want = 5
		case "repeat-beam":
			want = 2
		case "repeat-witnesses":
			want = 1
		case "controls":
			want = 6
		case "witnesses":
			want = 2
		}
		paths, e := filepath.Glob(filepath.Join(root, group, "*-recheck-both.json"))
		check(e == nil && len(paths) == want, group)
		seen := map[string]bool{}
		for _, f := range paths {
			key := strings.TrimSuffix(f, ".json")
			r := get(key)
			q := text(r["question"])
			scope := target(q)
			check(q != "" && !seen[q] && r["coverage"] == "unknown", key)
			seen[q] = true
			m["cases"]++
			load := func(d row) []row {
				result, e := show(rows(d["final"]), rows(d["annotations"]), "both")
				check(e == nil && enc(result) == enc(d["input"]), key+" source binding")
				if d["initial"] != nil {
					m["searches"]++
					for _, hit := range rows(d["initial"]) {
						check(hit["search_method"] == "rrf_hybrid" && hit["fallback_triggered"] == false, key+" fallback")
					}
					for _, w := range d["walks"].([]any) {
						v := w.(row)
						m["walks"]++
						g, b, f := rows(v["guided"]), rows(v["earlier"]), rows(v["later"])
						cross := intersect(g, b, f)
						check(enc(cross) == enc(v["both"]), key+" paths")
						if len(g) == 0 {
							m["emptyGuided"]++
						}
						if len(b)+len(f) == 0 {
							m["emptyOrder"]++
						}
						if len(cross) == 0 {
							m["noIntersection"]++
						}
					}
				}
				return result
			}
			hash := text(r["logHash"])
			check(len(hash) == 64 && filepath.Base(hash) == hash, key)
			data, e := os.ReadFile(filepath.Join(root, "drafts", hash+".json"))
			var log map[string]attempt
			check(e == nil && fmt.Sprintf("%x", sha256.Sum256(data)) == hash && json.Unmarshal(data, &log) == nil, key+" log")
			for _, a := range log {
				m["calls"]++
				u := a.Usage
				check(u["model"] == "gpt-6-luna" && u["effort"] == "medium", key+" effort")
				if u["status"] != "completed" {
					m["incomplete"]++
				}
				for _, name := range []string{"input", "output", "reasoning"} {
					n, e := number(u[name])
					check(e == nil && n >= 0, key)
					m[name] += n
					if name == "reasoning" && n > 0 {
						m["reasoningCalls"]++
					}
				}
			}
			initial := scopedRows(load(r), scope)
			d, why := decision(log["first"], scope, initial, q)
			cause, _ := cue(q, d, why, initial)
			if repeat {
				cause = "reverse"
			}
			check(cause == r["trigger"], key)
			base := initial
			if repeat {
				previous := filepath.Join(root, strings.TrimPrefix(group, "repeat-"))
				prior, err := priorRows(previous, q, scope)
				check(err == nil, key+" prior")
				initial, err = align(prior, load(r["matchedRead"].(row)))
				check(err == nil && r["orderDigest"] == digest(initial), key+" repeat order")
				base = initial
				check(r["extra"] == nil && enc(get(filepath.Join(previous, filepath.Base(key)))["competition"]) == enc(r["competition"]), key+" repeat metadata")
			} else if cause != "" {
				m["followed"]++
				base, e = extend(initial, scopedRows(load(r["extra"].(row)), scope))
				check(e == nil, key)
			}
			check(r["added"] == float64(len(base)-len(initial)), key+" extra")
			m["added"] += len(base) - len(initial)
			all := base
			var links []contest
			check(enc(r["related"]) == enc(r["reopened"]), key+" account reread")
			slots := requestedSlots(q, base)
			if len(slots) > 0 {
				linked := r["related"].(row)
				if repeat {
					check(strings.Contains(text(linked["index"].(row)["statement"]), "a.assessment"), key+" missing assessed state")
				}
				more := load(linked)
				check(enc(slots) == enc(linked["index"].(row)["params"].(row)["slots"]), key+" slots")
				links, e = checkAccounts(rows(linked["index"]), more, strings.Contains(text(linked["index"].(row)["statement"]), "a.assessment"))
				check(e == nil, key+" account history")
				all, e = extend(base, more)
				check(e == nil, key)
			} else {
				check(r["related"] == nil, key)
			}
			check(enc(links) == enc(r["competition"]) && r["linked"] == float64(len(all)-len(base)), key+" projection")
			m["linked"] += len(all) - len(base)
			now := load(r["fresh"].(row))
			check(unchanged(all, now) && (scope == "" || len(now) == 1 && now[0]["source"] == scope), key+" cutoff/scope")
			src, e := sources(now)
			check(e == nil, key)
			plain, added := log["plain"]
			check(added == (len(all) > len(initial)), key)
			if !added {
				plain = log["first"]
			}
			marked, exposed := log["marked"]
			check(exposed == (len(links) > 0), key+" exposure")
			if !exposed {
				marked = plain
			}
			a, before := decision(plain, scope, now, q)
			b, after := decision(marked, scope, now, q)
			check(enc(summary(plain, a, before)) == enc(r["baseline"]) && enc(summary(marked, b, after)) == enc(r["marked"]), key)
			pg, mg := guarded(a, before, links), guarded(b, after, links)
			check(pg == r["plainGuard"] && mg == r["guard"] && released(mg) == r["release"], key+" policy")
			m["plain_"+released(before)]++
			m["guardAlone_"+released(pg)]++
			m["marked_"+released(after)]++
			m["release_"+released(mg)]++
			if exposed {
				m["exposed"]++
				cases = append(cases, row{"group": group, "case": filepath.Base(key), "state": links[0].State, "plain": before, "guardAlone": pg, "marked": after, "guard": mg})
			}
			if mg == "supported" || mg == "conflict" {
				check(enc(b.Claims) == enc(r["claims"]), key)
				for _, cl := range b.Claims {
					for _, ref := range cl.Refs {
						m["citations"]++
						check(ref.Quote != "" && strings.Contains(src[ref.ID], ref.Quote) && (scope == "" || scope == ref.ID), key+" citation")
					}
				}
			} else {
				check(r["claims"] == nil, key+" leaked")
			}
		}
	}
	b, e := json.MarshalIndent(row{"groups": counts, "comparisons": cases}, "", "  ")
	check(e == nil && os.WriteFile(filepath.Join(root, "audit.json"), append(b, '\n'), 0600) == nil, "audit")
}
