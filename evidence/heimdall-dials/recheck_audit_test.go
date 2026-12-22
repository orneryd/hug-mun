package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
)

// This second check reads an actual HTTP response, the authorized readback,
// and the privately retained model attempts. It never calls the provider.
func TestCapturedRechecks(t *testing.T) {
	root := os.Getenv("DIAL_RECHECK_AUDIT")
	if root == "" {
		t.Skip("requires private HTTP traces")
	}
	check, get, enc, rows := captureReader(t)
	totals := map[string]map[string]int{}
	cases := []row{}
	for _, dir := range []string{"beam", "arrival-*", "later", "police"} {
		paths, e := filepath.Glob(filepath.Join(root, dir, "*-recheck-both.json"))
		check(e == nil && len(paths) == 20, dir)
		m := map[string]int{}
		totals[dir] = m
		for _, path := range paths {
			key := strings.TrimSuffix(path, ".json")
			r := get(key)
			hash := text(r["logHash"])
			check(len(hash) == 64 && filepath.Base(hash) == hash, key)
			blob, e := os.ReadFile(filepath.Join(root, "drafts", hash+".json"))
			check(e == nil && fmt.Sprintf("%x", sha256.Sum256(blob)) == hash, key)
			var log struct {
				Initial, Retry, Final, Matched attempt
				Phrase                         string
			}
			check(json.Unmarshal(blob, &log) == nil, key)
			scope := target(text(r["question"]))
			check(scope == r["scope"] && r["message"] == nil && r["coverage"] == "unknown", key)
			m["questions"]++
			input := func(d row) []row {
				given, e := show(rows(d["final"]), rows(d["annotations"]), "both")
				check(e == nil && enc(given) == enc(d["input"]), key+" changed projection")
				if d["initial"] != nil {
					m["searches"]++
					for _, hit := range rows(d["initial"]) {
						check(hit["search_method"] == "rrf_hybrid" && hit["fallback_triggered"] == false, key+" fallback")
					}
					for _, w := range d["walks"].([]any) {
						m["walks"]++
						step := w.(row)
						near, back, fwd := rows(step["guided"]), rows(step["earlier"]), rows(step["later"])
						x := intersect(near, back, fwd)
						check(enc(x) == enc(step["both"]), key+" bad intersection")
						if len(near) == 0 {
							m["emptyGuided"]++
						}
						if len(back)+len(fwd) == 0 {
							m["emptyOrder"]++
						}
						if len(x) == 0 {
							m["noIntersection"]++
						}
					}
				}
				return given
			}
			first := scopedRows(input(r), scope)
			check(len(first) > 0, key+" initial")
			draft, reason := decision(log.Initial, scope, first, text(r["question"]))
			trigger, phrase := cue(text(r["question"]), draft, reason, first)
			check(r["trigger"] == trigger && phrase == log.Phrase, key+" trigger")
			all := first
			paid := []attempt{log.Initial}
			if trigger != "" {
				m["followed"]++
				next := scopedRows(input(r["extra"].(row)), scope)
				all, e = extend(first, next)
				check(e == nil, key)
				paid = append(paid, log.Retry)
				if len(all) > len(first) {
					m["expanded"]++
					paid = append(paid, log.Final)
					check(scope == "" && r["order"] != "shared", key+" scope")
				} else {
					check(r["order"] == "shared" && reflect.DeepEqual(log.Retry, log.Final), key)
				}
			} else {
				check(r["extra"] == nil && reflect.DeepEqual(log.Initial, log.Final) && reflect.DeepEqual(log.Retry, log.Final), key)
			}
			paired := ""
			oldDecision := ""
			if os.Getenv("DIAL_REASONING") == "medium" {
				earlier := os.Getenv("DIAL_PRIOR")
				check(earlier != "", key)
				previous := get(filepath.Join(earlier, filepath.Base(filepath.Dir(path)), filepath.Base(key)))
				ordered := scopedRows(inputForPrior(previous, rows), scope)
				if v, ok := previous["extra"].(row); ok {
					ordered, e = extend(ordered, scopedRows(inputForPrior(v, rows), scope))
					check(e == nil, key)
				}
				oldDecision = text(previous["lastDraft"].(row)["decision"])
				trace := r["matched"].(row)
				check(previous["question"] == r["question"] && enc(ordered) == enc(trace["before"]) && reflect.DeepEqual(trace["before"], trace["after"]), key+" fixed inputs")
				matched, why := decision(log.Matched, scope, ordered, text(r["question"]))
				paired = why
				check(why == trace["decision"] && enc(log.Matched.Usage) == enc(trace["usage"]) && digest(matched.Claims) == trace["claimHash"] && enc(matched.Claims) == enc(trace["claims"]), key+" fixed inference")
				if paired == "supported" && oldDecision != "supported" {
					m["pairedGain"]++
				}
				if paired != "supported" && oldDecision == "supported" {
					m["pairedLoss"]++
				}
				if reason == "supported" && paired != "supported" {
					m["pairedLossVsFirst"]++
				}
				m["paired_"+paired]++
				switch trace["reuse"] {
				case "separate":
					paid = append(paid, log.Matched)
					m["separate"]++
				case "first":
					check(reflect.DeepEqual(log.Matched, log.Initial) && enc(first) == enc(ordered), key+" reused initial")
				case "final":
					check(reflect.DeepEqual(log.Matched, log.Final) && enc(all) == enc(ordered), key+" reused final")
				default:
					t.Fatal("unknown reuse mode")
				}
			}
			for _, a := range paid {
				if os.Getenv("DIAL_REASONING") == "medium" {
					check(a.Usage["effort"] == "medium", key+" wrong effort")
					n := int(a.Usage["reasoning"].(float64))
					m["reasoning"] += n
					if n > 0 {
						m["positiveReasoning"]++
					}
					if a.Usage["status"] != "completed" {
						m["incomplete"]++
					}
				}
				check(a.Usage["model"] == "gpt-6-luna", key)
				m["calls"]++
				for _, k := range []string{"input", "output"} {
					m[k] += int(a.Usage[k].(float64))
				}
			}
			added := len(all) - len(first)
			check(r["added"] == float64(added), key)
			m["added"] += added
			m["initialRows"] += len(first)
			after := input(r["fresh"].(row))
			check(unchanged(all, after), key+" stale data")
			original, _ := sources(first)
			delivered, _ := sources(all)
			current, err := sources(after)
			check(err == nil && reflect.DeepEqual(delivered, current), key)
			retry, retryWhy := decision(log.Retry, scope, first, text(r["question"]))
			final, last := decision(log.Final, scope, all, text(r["question"]))
			check(enc(r["initialDraft"]) == enc(summary(log.Initial, draft, reason)) && enc(r["retry"]) == enc(summary(log.Retry, retry, retryWhy)) && enc(r["lastDraft"]) == enc(summary(log.Final, final, last)), key)
			if os.Getenv("DIAL_REVISED") != "1" {
				_, replay := inspectPolicy(log.Final.Body, text(log.Final.Usage["status"]), scope, all, text(r["question"]), true)
				m["replay_"+replay]++
			}
			m["first_"+reason]++
			m["retry_"+retryWhy]++
			m["last_"+last]++
			release := text(r["release"])
			m["release_"+release]++
			if final.Status == "supported" && retry.Status != "supported" {
				m["gainedVsRetry"]++
			}
			if final.Status != "supported" && retry.Status == "supported" {
				m["lostVsRetry"]++
			}
			changed := func(a, b proposal) bool {
				if len(a.Claims) == 0 || len(b.Claims) == 0 {
					return false
				}
				if len(a.Claims) != len(b.Claims) {
					return true
				}
				for i, c := range a.Claims {
					if c.Text != b.Claims[i].Text {
						return true
					}
				}
				return false
			}
			if changed(draft, final) {
				m["textChanged"]++
			}
			if changed(retry, final) {
				m["changedVsRetry"]++
			}
			cited := false
			switch last {
			case "supported", "conflict":
				check(release == last && enc(r["claims"]) == enc(final.Claims), key+" wrong release")
				for _, c := range final.Claims {
					m["claims"]++
					check(len(c.Refs) > 0, key+" uncited")
					for _, ref := range c.Refs {
						m["references"]++
						check(ref.Quote != "" && (scope == "" || ref.ID == scope) && strings.Contains(delivered[ref.ID], ref.Quote) && strings.Contains(current[ref.ID], ref.Quote), key+" unsupported address or quote")
						if original[ref.ID] == "" {
							cited = true
						}
					}
				}
			case "unknown":
				check(release == "unknown" && r["claims"] == nil, key)
			default:
				check(release == "withheld" && r["claims"] == nil, key)
			}
			if cited {
				m["usedAdditional"]++
			}
			item := row{"case": filepath.Base(key), "group": dir, "first": reason, "trigger": trigger, "retry": retryWhy, "final": last, "release": release, "added": added, "citesAdditional": cited}
			if paired != "" {
				item["pairedMedium"] = paired
				item["pairedNone"] = oldDecision
			}
			cases = append(cases, item)
		}
	}
	b, e := json.MarshalIndent(row{"groups": totals, "cases": cases}, "", "  ")
	check(e == nil && os.WriteFile(filepath.Join(root, "audit.json"), append(b, '\n'), 0600) == nil, "write")
}

func inputForPrior(d row, rows func(any) []row) []row {
	a, e := show(rows(d["final"]), rows(d["annotations"]), "both")
	if e != nil {
		panic(e)
	}
	return a
}
