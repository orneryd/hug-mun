//go:build hugmunlive

package main

import (
	"context"
	"errors"

	"reflect"
	"strings"
	"time"
	"unicode/utf8"

	"github.com/orneryd/nornicdb/pkg/auth"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
)

func init() {
	registerGeneration = func(p *assistant, actions map[string]h.ActionFunc) {
		actions["narrate"] = h.ActionFunc{Description: "Answer two to four status questions separated by semicolons, question marks or and. Quote names containing separators. Use ISO dates.", Category: "query", Handler: p.narrate, InputSchema: []byte(`{"type":"object","properties":{"question":{"type":"string","maxLength":1024}},"required":["question"],"additionalProperties":false}`)}
		actions["generate"] = h.ActionFunc{Description: "Return cited status facts for up to four questions. Quote the entity and supply ISO dates for historical status.", Category: "query", Handler: p.generate, InputSchema: []byte(`{"type":"object","properties":{"questions":{"type":"array","minItems":1,"maxItems":4,"items":{"type":"string","maxLength":1024}}},"required":["questions"],"additionalProperties":false}`)}
	}
}

// An activeSource pointer selects one immutable revision. Legacy single-source
// claims are accepted only if the evidence also attests the projected state.
const liveSupport = "MATCH (c:Claim {key:$claim})-[:SUPPORTED_BY]->(s:Evidence) WHERE c.activeSource IS NULL OR s.key = c.activeSource RETURN s.key AS source, s.content AS quote, s.state AS observed LIMIT 2"

type fact struct{ database, entity, day, claim, source, value, quote, alias string }
type liveRead struct {
	h.DatabaseRouter
	caller                       h.ActionContext
	name, observed, quote, alias string
	unsupported                  bool
}

func (d *liveRead) permission(ctx context.Context) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	a, b := auth.ResolveDatabaseReadAccess(d.caller.DatabaseAccessMode, d.caller.ResolvedAccess, d.name)
	if !a || !b {
		return errors.New("read denied")
	}
	return nil
}

func (d *liveRead) Query(ctx context.Context, name, query string, args row) ([]row, error) {
	if name != d.name {
		return nil, errors.New("database changed")
	}
	if err := d.permission(ctx); err != nil {
		return nil, err
	}
	switch query {
	case lookup:
		d.alias, _ = args["term"].(string)
	case timeline, guided:
	case mentions:
		// Keep the complete registered spelling in the same bounded lookup. A
		// second match remains ambiguous even when a possessive seems likely.
		terms, _ := args["terms"].([]any)
		seen := make(map[string]bool, len(terms))
		for _, item := range terms {
			term, _ := item.(string)
			seen[term] = true
		}
		for _, item := range terms {
			term, _ := item.(string)
			if base, ok := strings.CutSuffix(term, "'s"); ok && base != "" && !seen[base] {
				terms = append(terms, base)
				seen[base] = true
			}
		}
		args = row{"terms": terms}
	case supporting:
		query = liveSupport
	default:
		d.unsupported = true
		return nil, errors.New("unsupported projection")
	}
	rows, err := d.DatabaseRouter.Query(ctx, name, query, args)
	if err == nil && query == liveSupport && len(rows) == 1 {
		d.observed, _ = rows[0]["observed"].(string)
		d.quote, _ = rows[0]["quote"].(string)
	}
	return rows, err
}

func questions(v any) []string {
	switch a := v.(type) {
	case []string:
		return a
	case []any:
		if len(a) > 4 {
			return nil
		}
		items := make([]string, len(a))
		for i, x := range a {
			items[i], _ = x.(string)
		}
		return items
	}
	return nil
}

// Every validation repeats resolution, the explicit timeline, guided as-of
// traversal and the source join. Keep data private until the entire batch agrees.
func (p *assistant) snapshot(c h.ActionContext, name string, qs []string) ([]fact, string, error) {
	facts := make([]fact, 0, len(qs))
	for _, q := range qs {
		d := &liveRead{DatabaseRouter: c.Database, caller: c, name: name}
		request := c
		request.Database = d
		request.Params = row{"question": q}
		a, err := p.ask(request)
		if d.unsupported {
			return nil, "clarify", nil
		}
		if err != nil {
			return nil, "", err
		}
		if a.Message != "status" {
			switch a.Message {
			case "unknown", "ambiguous", "conflict", "blocked", "unverified", "disagreement", "bound":
				return nil, a.Message, nil
			}
			return nil, "clarify", nil
		}
		rows, _ := a.Data["rows"].([]row)
		if len(rows) != 1 {
			return nil, "unverified", nil
		}
		r := rows[0]
		get := func(k string) string { s, _ := r[k].(string); return s }
		f := fact{name, get("entity"), get("day"), get("claim"), get("source"), get("value"), d.quote, d.alias}
		if f.entity == "" || f.claim == "" || f.source == "" || f.quote == "" || f.value == "" || f.value != d.observed || !utf8.ValidString(f.value) || !utf8.ValidString(f.source) || len(f.value)+len(f.source) > 2048 {
			return nil, "unverified", nil
		}
		facts = append(facts, f)
	}
	return facts, "", nil
}

// A trusted host can coordinate with a writer at a token boundary. It receives
// neither the token nor the caller's draft. No request parameter installs it.
type tokenObserver interface{ FactProgress(context.Context) error }

func (p *assistant) generate(c h.ActionContext) (*h.ActionResult, error) {
	if c.Context == nil || c.Database == nil || c.DatabaseAccessMode == nil || c.ResolvedAccess == nil {
		return nil, errors.New("caller required")
	}
	qs := questions(c.Params["questions"])
	if len(qs) == 0 || len(qs) > 4 {
		return nil, errors.New("one to four status questions required")
	}
	for _, q := range qs {
		if strings.TrimSpace(q) == "" || len(q) > 1024 {
			return nil, errors.New("invalid question")
		}
	}
	ctx, cancel := context.WithTimeout(c.Context, 5*time.Second)
	defer cancel()
	c.Context = ctx
	name, err := c.Database.ResolveDatabase(c.Database.DefaultDatabaseName())
	if err != nil || name == "" {
		return nil, errors.New("database unavailable")
	}
	authz := liveRead{caller: c, name: name}
	obs, _ := c.Database.(tokenObserver)
	stop := func(reason string, n int) *h.ActionResult {
		data := result(reason)
		data["attempts"] = n
		return &h.ActionResult{Success: true, Message: reason, Data: data}
	}
	for attempt := 1; attempt <= 3; attempt++ {
		base, reason, err := p.snapshot(c, name, qs)
		if err != nil {
			return nil, err
		}
		if reason != "" {
			return stop(reason, attempt), nil
		}
		var draft strings.Builder
		rows := make([]row, 0, len(base))
		changed := false
		for i, f := range base {
			r := p.model.Load()
			if r == nil {
				return nil, errors.New("assistant stopped")
			}
			m := surface(r.bits, qs[i])
			prev := start
			for j := 0; j < int(vocab); j++ {
				tok := m.next(prev, f.source != "" && f.value != "")
				if tok == hold {
					return stop("unverified", attempt), nil
				}
				part := f.emit(tok)
				prev = tok
				if err := ctx.Err(); err != nil {
					return nil, err
				}
				draft.WriteString(part)
				if obs != nil {
					if err := obs.FactProgress(ctx); err != nil {
						return nil, errors.New("generation interrupted")
					}
				}
				if tok == valueSlot || tok == endCitation {
					current, why, e := p.snapshot(c, name, qs)
					if e != nil {
						return nil, e
					}
					if why != "" {
						return stop(why, attempt), nil
					}
					if !reflect.DeepEqual(base, current) {
						changed = true
						break
					}
				}
				if tok == endCitation {
					break
				}
			}
			if !changed && prev != endCitation {
				return stop("unverified", attempt), nil
			}
			if changed {
				break
			}
			rows = append(rows, row{"value": f.value, "citation": row{"database": name, "entity": f.entity, "day": f.day, "claim": f.claim, "source": f.source}})
		}
		if changed {
			continue
		}
		if err := authz.permission(ctx); err != nil {
			return nil, err
		}
		data := result("facts", rows...)
		data["attempts"] = attempt
		return &h.ActionResult{Success: true, Message: strings.TrimSuffix(draft.String(), "\n"), Data: data}, nil
	}
	return stop("unstable", 3), nil
}
