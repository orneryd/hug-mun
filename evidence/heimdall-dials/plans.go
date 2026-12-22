package main

import (
	"regexp"
	"strings"
	"time"
)

var (
	explicitDay      = regexp.MustCompile(`\b\d{4}-\d\d-\d\d\b`)
	relativeDayLower = regexp.MustCompile(`\bnext (?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b`)
	moved            = regexp.MustCompile(`^I (?:rescheduled|moved) my visit to (` + namePattern + `) on (\d{4}-\d\d-\d\d) from (` + clockPattern + `) to (` + clockPattern + `)\.$`)
	free             = regexp.MustCompile(`^I am (?:free|available) for my visit to (` + namePattern + `) on (\d{4}-\d\d-\d\d) at (` + clockPattern + `)\.$`)
	attended         = regexp.MustCompile(`^I visited (` + namePattern + `) on (\d{4}-\d\d-\d\d) at (` + clockPattern + `)\.$`)
)

func readVisit(a account, body string) (account, bool) {
	for _, spec := range []struct {
		pattern *regexp.Regexp
		role    string
	}{{moved, "plan"}, {free, "availability"}, {attended, "reported visit"}} {
		m := spec.pattern.FindStringSubmatch(body)
		if m == nil {
			continue
		}
		if _, err := time.Parse("2006-01-02", m[2]); err != nil {
			return account{}, false
		}
		a.Role, a.Subject, a.Anchor, a.Value = spec.role, m[1], m[2], m[3]
		if spec.pattern == moved {
			a.Old, a.Value, a.Change = m[3], m[4], "reschedule"
		}
		a.Slot = "visit|" + a.Speaker + "|" + a.Subject + "|" + a.Anchor
		return a, true
	}
	return account{}, false
}

// Separate role lanes. No account is promoted to an established occurrence.
func lane(a account) string {
	switch a.Role {
	case "availability", "reported visit", "possible vehicle":
		return a.Role
	default:
		return "plan"
	}
}
func visitState(history []account) contest {
	values := map[string]string{}
	state := "reported"
	for _, a := range activeAccounts(history) {
		role := lane(a)
		if a.Change != "" && a.Replaces == "" && a.MovedFrom == "" {
			return contest{"unresolved target", history}
		}
		if v := values[role]; v != "" && v != minute(a.Value) {
			return contest{"competing " + role + " values", history}
		}
		values[role] = minute(a.Value)
		if a.MovedFrom != "" {
			state = "rescheduled"
		}
		if a.Replaces != "" {
			state = "corrected"
		}
	}
	if len(values) > 1 {
		state += " with independent roles"
	}
	return contest{state, history}
}

func requestRole(q string) string {
	q = strings.ToLower(q)
	switch {
	case strings.Contains(q, "available") || strings.Contains(q, "free at") || strings.Contains(q, "availability") || strings.Contains(q, "i free"):
		return "availability"
	case strings.Contains(q, "actually visit") || strings.Contains(q, "did i visit"):
		return "reported visit"
	case strings.Contains(q, "original") || strings.Contains(q, "before the change"):
		return "original plan"
	case strings.Contains(q, "visit") && (strings.Contains(q, "when") || strings.Contains(q, "time")):
		return "plan"
	}
	return ""
}

// A correction withdraws one record. A reschedule leaves the prior plan
// historically valid. For the original plan, follow the first record through
// corrections only, stopping at the first genuine schedule change.
func focusIDs(q string, groups []contest) []string {
	var ids []string
	for _, g := range groups {
		if len(g.Accounts) == 0 {
			continue
		}
		if g.Accounts[0].Role == "possible vehicle" {
			for _, a := range g.Accounts {
				ids = append(ids, a.ID)
			}
			continue
		}
		want := requestRole(q)
		if want == "original plan" {
			id := ""
			for _, a := range g.Accounts {
				if lane(a) != "plan" {
					continue
				}
				if (id == "" && a.Change == "") || (id != "" && a.Replaces == id) {
					id = a.ID
				}
			}
			if id != "" {
				ids = append(ids, id)
			}
			continue
		}
		for _, a := range activeAccounts(g.Accounts) {
			if lane(a) == want {
				ids = append(ids, a.ID)
			}
		}
	}
	return ids
}

// Stable promotion only. The source row and linked reply stay together.
func prioritize(rows []row, ids []string) []row {
	order := map[string]bool{}
	for _, id := range ids {
		order[id] = true
	}
	out := make([]row, 0, len(rows))
	for _, match := range []bool{true, false} {
		for _, r := range rows {
			if order[text(r["source"])] == match {
				out = append(out, r)
			}
		}
	}
	return out
}
