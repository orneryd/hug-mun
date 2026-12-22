package main

import (
	"encoding/json"
	"errors"
	"os"
	"regexp"
	"sort"
	"strings"
	"time"
)

// These are attributed accounts, never entries in a trusted state ledger.
// Replaces is an address. No earlier source or independent witness is edited.
type account struct {
	ID, Speaker, Slot, Subject, Anchor, Role, Value string
	Seq                                             int
	Old, Replaces                                   string
	Change                                          string `json:",omitempty"`
	MovedFrom                                       string `json:",omitempty"`
}

const clockPattern = `(?:1[0-2]|[1-9])(?::[0-5][0-9])? [AP]M`
const namePattern = `[A-Z][a-z]+(?: [A-Z][a-z]+){0,3}`

var datedVisit = regexp.MustCompile(`^(Correction: )?[Mm]y visit to (` + namePattern + `) on (\d{4}-\d\d-\d\d) is at (` + clockPattern + `)(?: instead of (` + clockPattern + `))?\.$`)
var visitName = regexp.MustCompile(`\bvisit (` + namePattern + `)\b`)
var freeFor = regexp.MustCompile(`\bfree at ` + clockPattern + ` next [A-Z][a-z]+ for my (` + namePattern + `) visit\b`)
var relativeDay = regexp.MustCompile(`\bnext (?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b`)
var clockWord = regexp.MustCompile(`\b` + clockPattern + `\b`)
var colorWord = regexp.MustCompile(`(?i)\b(?:green|blue|red|white|black|yellow|silver|gray|grey|brown)\b`)
var placeWord = regexp.MustCompile(`\b(?:[Aa]t|near|by) (?:the )?(` + namePattern + `)\b`)
var plateWord = regexp.MustCompile(`\b([A-Z][0-9])[A-Z0-9]*\b`)
var startWord = regexp.MustCompile(`(?i)\b(?:first two|start|starts|started|beginning)\b`)
var quotedReport = regexp.MustCompile(`(?i)\b(?:repeating|relaying|dispatcher|they said)\b`)

func minute(v string) string {
	t, e := time.Parse("3:04 PM", v)
	if e != nil {
		t, e = time.Parse("3 PM", v)
	}
	if e != nil {
		return ""
	}
	return t.Format("15:04")
}
func identify(id, speaker, body string, seq int) (account, bool) {
	a := account{ID: id, Speaker: speaker, Seq: seq}
	if id == "" || speaker == "" {
		return account{}, false
	}
	if os.Getenv("DIAL_PLANS") == "1" {
		if v, ok := readVisit(a, body); ok {
			return v, true
		}
	}
	switch {
	case datedVisit.MatchString(body):
		m := datedVisit.FindStringSubmatch(body)
		if _, e := time.Parse("2006-01-02", m[3]); e != nil {
			return account{}, false
		}
		a.Subject, a.Anchor, a.Role, a.Value = m[2], m[3], "plan", m[4]
		if m[1] != "" && m[5] != "" && minute(m[5]) != minute(m[4]) {
			a.Old = m[5]
		}
	case len(relativeDay.FindAllString(body, -1)) == 1 && len(clockWord.FindAllString(body, -1)) == 1:
		a.Anchor, a.Value = relativeDay.FindString(body), clockWord.FindString(body)
		if m := freeFor.FindStringSubmatch(body); m != nil {
			a.Subject, a.Role = m[1], "availability"
		} else if m := visitName.FindStringSubmatch(body); m != nil && strings.Contains(body, "planning to visit "+m[1]) {
			a.Subject, a.Role = m[1], "possible plan"
		} else {
			return account{}, false
		}
	default:
		loc := placeWord.FindAllStringSubmatch(body, -1)
		tag := plateWord.FindAllStringSubmatch(body, -1)
		if len(loc) != 1 || len(tag) != 1 || !startWord.MatchString(body) || len(colorWord.FindAllString(body, -1)) != 1 || quotedReport.MatchString(body) {
			return account{}, false
		}
		a.Subject, a.Anchor, a.Role, a.Value = loc[0][1], tag[0][1], "possible vehicle", colorWord.FindString(body)
		a.Slot = "vehicle|" + a.Subject + "|" + a.Anchor
		return a, true
	}
	if os.Getenv("DIAL_PLANS") == "1" && a.Old != "" {
		a.Change = "correction"
	}
	a.Slot = "visit|" + speaker + "|" + a.Subject + "|" + a.Anchor
	return a, true
}

func activeAccounts(history []account) []account {
	retired := map[string]bool{}
	for _, a := range history {
		if a.MovedFrom != "" {
			retired[a.MovedFrom] = true
		}
		if a.Replaces != "" {
			retired[a.Replaces] = true
		}
	}
	var live []account
	for _, a := range history {
		if !retired[a.ID] {
			live = append(live, a)
		}
	}
	return live
}

// Apply only to an ordered, source-unique history. A revision has to name
// the old time. Repeated mentions of that time defeat unique targeting.
func resolve(a account, history []account) account {
	a.Replaces, a.MovedFrom = "", ""
	if a.Old == "" || a.Role != "plan" || minute(a.Old) == "" || minute(a.Old) == minute(a.Value) {
		return a
	}
	for _, b := range activeAccounts(history) {
		if b.Slot != a.Slot || b.Speaker != a.Speaker || b.Role != "plan" || minute(b.Value) != minute(a.Old) {
			continue
		}
		if a.Replaces != "" || b.Seq >= a.Seq {
			a.Replaces = ""
			return a
		}
		a.Replaces = b.ID
	}
	if a.Change == "reschedule" {
		a.MovedFrom, a.Replaces = a.Replaces, ""
	}
	return a
}

const writeAccount = `MATCH (m:Statement {key:$key})
CREATE (m)-[:HAS_ACCOUNT]->(a:Account {slot:$slot,detail:$detail,replaces:$replaces,assessment:$assessment})
RETURN m.key AS source`
const readAccounts = `MATCH (m:Statement)-[:HAS_ACCOUNT]->(a:Account)
WHERE a.slot IN $slots AND m.seq <= $cutoff
RETURN m.key AS source,a.detail AS detail,a.replaces AS replaces,a.slot AS slot,a.assessment AS assessment ORDER BY source`

func storeAccount(s session, a account, state string) (row, error) {
	data, e := json.Marshal(a)
	if e != nil {
		return nil, e
	}
	params := row{"key": a.ID, "detail": string(data), "slot": a.Slot, "replaces": a.Replaces, "assessment": state}
	r, e := s.query(writeAccount, params)
	if e != nil || len(r) != 1 || r[0]["source"] != a.ID {
		return nil, errors.New("account write failed")
	}
	return row{"kind": "account", "statement": writeAccount, "params": params, "rows": r}, nil
}

var streetName = regexp.MustCompile(`\bon (` + namePattern + `)\b`)

func relevant(q string, a account, body string) bool {
	q = strings.ToLower(q)
	if os.Getenv("DIAL_PLANS") == "1" && a.Role != "possible vehicle" {
		if d := explicitDay.FindString(q); d != "" && d != a.Anchor {
			return false
		}
		if day := relativeDayLower.FindString(q); day != "" && day != strings.ToLower(a.Anchor) {
			return false
		}
		if strings.Contains(q, strings.ToLower(a.Subject)) && requestRole(q) != "" {
			return true
		}
	}
	if a.Role == "possible vehicle" {
		return strings.Contains(q, "colo") && strings.Contains(q, strings.ToLower(a.Subject)) && strings.Contains(q, strings.ToLower(a.Anchor))
	}
	if !strings.Contains(q, "visit") || (!strings.Contains(q, "time") && !strings.Contains(q, "when")) {
		return false
	}
	if strings.Contains(q, strings.ToLower(a.Subject)) {
		return true
	}
	for _, loc := range streetName.FindAllStringSubmatch(body, -1) {
		if strings.Contains(q, strings.ToLower(loc[1])) {
			return true
		}
	}
	return false
}
func requestedSlots(q string, rows []row) []string {
	if target(q) != "" {
		return nil
	}
	found := map[string]bool{}
	var slots []string
	for _, r := range rows {
		a, ok := accountOf(r)
		if ok && relevant(q, a, text(r["quote"])) && !found[a.Slot] {
			found[a.Slot] = true
			slots = append(slots, a.Slot)
		}
	}
	sort.Strings(slots)
	return slots
}
func accountOf(r row) (account, bool) {
	n, e := number(r["seq"])
	if e != nil {
		return account{}, false
	}
	return identify(text(r["source"]), text(r["speaker"]), text(r["quote"]), n)
}

type contest struct {
	State    string
	Accounts []account
}

func classify(history []account) contest {
	if os.Getenv("DIAL_PLANS") == "1" && len(history) > 0 && history[0].Role != "possible vehicle" {
		return visitState(history)
	}
	live := activeAccounts(history)
	values := map[string]bool{}
	possible := false
	for _, a := range live {
		v := minute(a.Value)
		if v == "" {
			v = strings.ToLower(a.Value)
		}
		values[v] = true
		possible = possible || a.Role != "plan"
	}
	state := ""
	if len(values) > 1 {
		state = "unresolved conflict"
		if possible {
			state = "possible alternatives, identity or role uncertain"
		}
	} else if len(live) < len(history) {
		state = "explicit correction"
	}
	return contest{state, history}
}
