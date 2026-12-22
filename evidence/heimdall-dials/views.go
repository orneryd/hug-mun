package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"reflect"
	"regexp"
	"strings"
	"unicode/utf8"

	h "github.com/orneryd/nornicdb/pkg/heimdall"
)

// Verified means an attributed substring with a checked lexical cue. It never
// certifies occurrence, identity, temporal validity or even speaker sincerity.
type span struct {
	Source     string `json:"source"`
	Field      string `json:"field"`
	Cue        string `json:"cue"`
	Value      string `json:"value"`
	Start      int    `json:"start"`
	End        int    `json:"end"`
	Lead       string `json:"lead,omitempty"`
	Subject    string `json:"subject,omitempty"`
	Modifiers  string `json:"modifiers,omitempty"`
	Predicate  string `json:"predicate,omitempty"`
	Complement string `json:"complement,omitempty"`
}
type rule struct {
	field       string
	scan, check *regexp.Regexp
}

func pattern(field, cue, token, check string) rule {
	return rule{field, regexp.MustCompile("(" + cue + ")(" + token + `)\b`), regexp.MustCompile("^(" + check + ")$")}
}

var lexicon = []rule{
	pattern("identifier", `(?i:\b(?:plate|tag) (?:starts|started|beginning|ends in|is) )`, `[A-Z0-9]{1,12}`, `[0-9A-Z]+`),
	pattern("fragment", `(?i:\b(?:first two characters|first character|first two|last two|last symbol|second symbol|starting|started|ends in|read|caught|last two looked like|first two looked like) )`, `[A-Z0-9]{1,12}`, `[0-9A-Z]+`),
	pattern("amount", `[$£€]`, `[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?`, `[0-9][0-9,.]*`),
	pattern("clock", `\b`, `(?:[01]?[0-9]|2[0-3]):[0-5][0-9](?: (?i:am|pm))?`, `\d\d?:\d\d(?: [AaPp][Mm])?`),
	pattern("date", `\b`, `(?i:January|February|March|April|May|June|July|August|September|October|November|December) [0-9]{1,2}(?:, [0-9]{4})?`, `[A-Za-z]+ \d\d?(?:, \d{4})?`),
	pattern("quantity", `\b`, `[0-9]+(?:\.[0-9]+)? (?i:years?|months?|weeks?|days?|hours?|minutes?|seconds?|miles?|km|people|times?)`, `[0-9.]+ [a-zA-Z]+`),
}

// Overlaps are resolved in rule order. A generic fragment does not establish
// the object being described.
func extract(source, body string) []span {
	result := []span{}
	seen := map[int]bool{}
	for _, r := range lexicon {
		for _, ix := range r.scan.FindAllStringSubmatchIndex(body, -1) {
			if seen[ix[4]] {
				continue
			}
			seen[ix[4]] = true
			result = append(result, span{Source: source, Field: r.field, Cue: body[ix[2]:ix[3]], Value: body[ix[4]:ix[5]], Start: ix[4], End: ix[5]})
		}
	}
	if os.Getenv("DIAL_CLAUSES") == "1" {
		result = append(result, clauses(source, body)...)
	}
	return result
}
func (x span) valid(source, body string) bool {
	if source == "" || x.Source != source || x.Start < len(x.Cue) || x.End <= x.Start || x.End > len(body) || !utf8.ValidString(body) || !utf8.ValidString(x.Value) || body[x.Start:x.End] != x.Value || body[x.Start-len(x.Cue):x.Start] != x.Cue {
		return false
	}
	if !x.partition() {
		return false
	}
	if x.Field == "clause" {
		for _, candidate := range clauses(source, body) {
			if candidate == x {
				return true
			}
		}
		return false
	}
	for _, r := range lexicon {
		if r.field == x.Field && r.check.MatchString(x.Value) {
			for _, ix := range r.scan.FindAllStringSubmatchIndex(body, -1) {
				if ix[4] == x.Start && ix[5] == x.End && ix[2] == x.Start-len(x.Cue) {
					return true
				}
			}
		}
	}
	return false
}
func fields(key, body, replyKey, reply string) ([]span, error) {
	if key == "" || body == "" || key == replyKey || (replyKey == "") != (reply == "") {
		return nil, errors.New("bad source pair")
	}
	out := extract(key, body)
	if replyKey != "" {
		out = append(out, extract(replyKey, reply)...)
	}
	for _, x := range out {
		if !x.valid(key, body) && !x.valid(replyKey, reply) {
			return nil, errors.New("unbound span")
		}
	}
	return out, nil
}

// Keep annotations separate from Statement text and its vector. Each parent
// has a projection even if no field could be verified.
const attach = `MATCH (m:Statement {key:$key})
CREATE (m)-[:HAS_REPORT_FIELDS]->(a:ReportFields {owner:$key,spans:$spans})
RETURN a.owner AS source`
const readFields = `MATCH (m:Statement)-[:HAS_REPORT_FIELDS]->(a:ReportFields)
WHERE m.key IN $keys AND m.seq <= $cutoff
RETURN m.key AS source,a.owner AS owner,a.spans AS spans ORDER BY source`

func show(rows, annotations []row, view string) ([]row, error) {
	if view == "raw" {
		return rows, nil
	}
	if view != "fields" && view != "both" {
		return nil, errors.New("unknown view")
	}
	byID := map[string][]span{}
	for _, r := range annotations {
		k := text(r["source"])
		var a []span
		if k == "" || k != r["owner"] || byID[k] != nil || json.Unmarshal([]byte(text(r["spans"])), &a) != nil || a == nil {
			return nil, errors.New("bad projection")
		}
		byID[k] = a
	}
	out := []row{}
	for _, r := range rows {
		k := text(r["source"])
		quote, _ := r["quote"].(string)
		reply, _ := r["reply"].(string)
		expected, err := fields(k, quote, text(r["replySource"]), reply)
		if err != nil || !reflect.DeepEqual(expected, byID[k]) {
			return nil, errors.New("missing or changed field binding")
		}
		a := row{"mentions": byID[k], "interpretation": "attributed wording only, incomplete"}
		for name, v := range r {
			if view == "both" || name == "source" || name == "speaker" || name == "seq" || name == "recorded" || name == "replySource" {
				a[name] = v
			}
		}
		out = append(out, a)
		delete(byID, k)
	}
	if len(byID) != 0 {
		return nil, errors.New("unexpected source")
	}
	return out, nil
}
func (p *dials) project(c h.ActionContext, out row, view string) error {
	s, e := p.open(c, false)
	if e != nil {
		return e
	}
	raw := out["final"].(call)
	var annotations call
	if view != "raw" {
		annotations, e = s.run(readFields, raw.Params)
		if e != nil {
			return e
		}
		out["annotations"] = annotations
	}
	input, e := show(raw.Rows, annotations.Rows, view)
	if e != nil {
		return e
	}
	out["view"], out["input"] = view, input
	return nil
}

// Only literal readback requests with an explicit address and field can
// bind an output. The scope router and ordinary status result stay visible.
var literal = regexp.MustCompile(`^What (plate characters|amount|clock time|date|quantity|first-person clause) (?:are|is) stated in report ([\pL\pN_-]+) alone\?$`)

func bind(q string, input []row) (span, string) {
	m := literal.FindStringSubmatch(q)
	if m == nil {
		return span{}, "unsupported request"
	}
	kind := map[string]string{"first-person clause": "clause", "plate characters": "identifier", "clock time": "clock", "date": "date", "quantity": "quantity", "amount": "amount"}[m[1]]
	var candidates []span
	for _, r := range input {
		a, _ := r["mentions"].([]span)
		for _, x := range a {
			if x.Source == m[2] && (x.Field == kind || kind == "identifier" && x.Field == "fragment") {
				candidates = append(candidates, x)
			}
		}
	}
	if len(candidates) == 0 {
		return span{}, "missing binding"
	}
	if len(candidates) > 1 {
		return span{}, "multiple mentions"
	}
	if candidates[0].Field != kind {
		return span{}, "unbound object"
	}
	return candidates[0], ""
}

type reportEmitter interface {
	EmitMention(string, string, func() bool) (string, error)
}

func (p *dials) report(c h.ActionContext, out row, q string) error {
	x, why := bind(q, out["input"].([]row))
	if why != "" {
		out["report"] = row{"withheld": why}
		return nil
	}
	plugin, ok := h.GetSubsystemManager().GetPlugin("hugmun")
	emitter, live := plugin.(reportEmitter)
	if !ok || !live {
		return errors.New("report overlay unavailable")
	}
	s, err := p.open(c, false)
	if err != nil {
		return err
	}
	first := out["final"].(call)
	checks := 0
	verify := func() bool {
		raw, e := s.run(evidence, first.Params)
		if e != nil || !reflect.DeepEqual(first.Rows, raw.Rows) {
			return false
		}
		next := row{"final": raw}
		if p.project(c, next, text(out["view"])) != nil {
			return false
		}
		current, why := bind(q, next["input"].([]row))
		checks++
		return why == "" && current == x
	}
	msg, err := emitter.EmitMention(x.Value, x.Source, verify)
	if err != nil || checks != 2 {
		return fmt.Errorf("report emission rejected after %d checks", checks)
	}
	out["report"] = row{"span": x, "checks": checks, "message": strings.TrimSpace(msg)}
	return nil
}
