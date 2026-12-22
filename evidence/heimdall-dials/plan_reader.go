package main

import (
	"encoding/json"
	"errors"
	"os"
	"path/filepath"

	h "github.com/orneryd/nornicdb/pkg/heimdall"
)

// Seal the evidence before Luna gets a turn. The first delivery is the
// primary endpoint even if a later, model-directed read supplies more.
func (p *dials) plans(c h.ActionContext, q string, out row) (row, error) {
	dir := os.Getenv("DIAL_RECHECK_LOG")
	if dir == "" || os.Getenv("DIAL_PLANS") != "1" || os.Getenv("DIAL_COMPETE") != "1" || os.Getenv("DIAL_REASONING") != "medium" || os.Getenv("DIAL_REVISED") != "1" {
		return nil, errors.New("requires plan study settings")
	}
	s, e := p.open(c, false)
	if e != nil {
		return nil, e
	}
	scope := target(q)
	cutoff := out["final"].(call).Params["cutoff"]
	base := scopedRows(out["input"].([]row), scope)
	if len(base) == 0 {
		return nil, errors.New("empty question scope")
	}
	linked, groups, trace, e := p.related(c, s, cutoff, q, base)
	if e != nil {
		return nil, e
	}
	focus := focusIDs(q, groups)
	delivered := prioritize(linked, focus)
	if os.Getenv("DIAL_PARSE_FILE") != "" {
		var detail row
		delivered, detail, e = p.expandSyntax(c, s, q, cutoff, delivered)
		if e != nil {
			return nil, e
		}
		out["syntax"] = detail
	}
	if _, e = sources(delivered); e != nil {
		return nil, e
	}
	key := digest(annotate(delivered, groups))
	out["firstHash"], out["focus"], out["groups"], out["trace"] = key, focus, groups, trace
	out["firstRows"] = delivered
	first, e := askLuna(c, q, annotate(delivered, groups))
	if e != nil {
		return nil, e
	}
	private := map[string]attempt{"first": first}
	draft, why := decision(first, scope, delivered, q)
	trigger, phrase := cue(q, draft, why, delivered)
	out["trigger"] = trigger
	full := delivered
	if trigger != "" {
		extra, e := p.extraEvidence(c, out, scope, phrase)
		if e != nil {
			return nil, e
		}
		next := scopedRows(extra["input"].([]row), scope)
		full, e = extend(delivered, next)
		if e != nil {
			return nil, e
		}
		redactQuery(extra)
		out["extra"] = extra
		if len(full) > len(delivered) {
			second, e := askLuna(c, q, annotate(full, groups))
			if e != nil {
				return nil, e
			}
			private["follow"] = second
		}
	}
	keys := []string{}
	for _, r := range full {
		keys = append(keys, text(r["source"]))
	}
	raw, e := s.run(evidence, row{"keys": keys, "cutoff": cutoff})
	if e != nil {
		return nil, e
	}
	fresh := row{"final": raw}
	if e = p.project(c, fresh, "both"); e != nil {
		return nil, e
	}
	_, rechecked, again, e := p.related(c, s, cutoff, q, base)
	if e != nil {
		return nil, e
	}
	if !unchanged(full, fresh["input"].([]row)) || digest(again) != digest(trace) || digest(rechecked) != digest(groups) {
		return nil, errors.New("unstable evidence")
	}
	out["fresh"], out["finalRows"], out["rechecked"] = fresh, full, again
	// This arm publishes delivery and usage only. Drafts are never scored or released.
	usage := row{}
	for name, a := range private {
		usage[name] = a.Usage
	}
	out["usage"] = usage
	b, e := json.Marshal(private)
	if e != nil {
		return nil, e
	}
	out["logHash"] = digest(private)
	if e = os.WriteFile(filepath.Join(dir, digest(private)+".json"), b, 0600); e != nil {
		return nil, e
	}
	return out, nil
}
