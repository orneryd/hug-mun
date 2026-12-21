//go:build hugmunlive

package main

import (
	"context"
	"errors"
	"fmt"
	"regexp"
	"strings"
	"time"
	"unicode/utf8"

	h "github.com/orneryd/nornicdb/pkg/heimdall"
)

// Each clause must stand alone. Do not infer a subject or carry dates forward.
var boundary = regexp.MustCompile(`(?i)"[^"\r\n]*"|[;?]\s*(?:and\s+)?|,?\s+and\s+`)

func clauses(q string) []string {
	if len(q) > 1024 || !utf8.ValidString(q) || strings.ContainsAny(q, "\r\n") {
		return nil
	}
	q = strings.TrimSuffix(strings.TrimSpace(q), "?")
	var out []string
	pos := 0
	for _, at := range boundary.FindAllStringIndex(q, -1) {
		if q[at[0]] == '"' {
			continue
		}
		out = append(out, strings.TrimSpace(q[pos:at[0]]))
		pos = at[1]
	}
	out = append(out, strings.TrimSpace(q[pos:]))
	if len(out) < 2 || len(out) > 4 {
		return nil
	}
	for _, part := range out {
		if part == "" || strings.Count(part, `"`)%2 != 0 {
			return nil
		}
	}
	return out
}

type sentence struct {
	basis    fact
	text     string
	attempts int
}

func (f fact) phrase(tok symbol) string {
	switch tok {
	case status:
		return fmt.Sprintf("%q is marked ", f.alias)
	case dated:
		return "On "
	case dateSlot:
		return fmt.Sprintf("%s, %q was marked ", f.day, f.alias)
	case endCitation:
		return "]."
	default:
		return f.emit(tok)
	}
}

// Each sentence has its own retry limit. A changed earlier citation can be
// repaired without rewriting later sentences. Nothing leaves before a clean pass.
func (p *assistant) narrate(c h.ActionContext) (*h.ActionResult, error) {
	q, _ := c.Params["question"].(string)
	qs := clauses(q)
	if len(qs) == 0 || len(c.Params) != 1 {
		return nil, errors.New("two to four independent status questions required")
	}
	if c.Context == nil || c.Database == nil || c.DatabaseAccessMode == nil || c.ResolvedAccess == nil {
		return nil, errors.New("caller required")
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
	stop := func(reason string) *h.ActionResult {
		return &h.ActionResult{Success: true, Message: reason, Data: result(reason)}
	}
	entries := make([]sentence, len(qs))
	base, reason, err := p.snapshot(c, name, qs)
	if err != nil {
		return nil, err
	}
	if reason != "" {
		return stop(reason), nil
	}
	for {
		for i, part := range qs {
			entry := &entries[i]
			if entry.text != "" && entry.basis == base[i] {
				continue
			}
			for {
				if entry.attempts >= 3 {
					return stop("unstable"), nil
				}
				entry.attempts++
				f := base[i]
				if f.alias == "" {
					return stop("unverified"), nil
				}
				model := p.model.Load()
				if model == nil {
					return nil, errors.New("assistant stopped")
				}
				lang := surface(model.bits, part)
				var draft strings.Builder
				prev := start
				for j := 0; j < int(vocab); j++ {
					tok := lang.next(prev, true)
					if tok == hold {
						return stop("unverified"), nil
					}
					draft.WriteString(f.phrase(tok))
					prev = tok
					if err := ctx.Err(); err != nil {
						return nil, err
					}
					if obs != nil {
						if err := obs.FactProgress(ctx); err != nil {
							return nil, errors.New("generation interrupted")
						}
					}
					if tok == valueSlot || tok == endCitation {
						now, why, e := p.snapshot(c, name, qs[i:i+1])
						if e != nil {
							return nil, e
						}
						if why != "" {
							return stop(why), nil
						}
						if f != now[0] {
							base[i] = now[0]
							break
						}
					}
					if tok == endCitation {
						break
					}
				}
				if f != base[i] {
					continue
				}
				if prev != endCitation {
					return stop("unverified"), nil
				}
				entry.basis = f
				entry.text = draft.String()
				break
			}
		}
		// Final sweep catches changes made during a different statement.
		current, why, e := p.snapshot(c, name, qs)
		if e != nil {
			return nil, e
		}
		if why != "" {
			return stop(why), nil
		}
		clean := true
		for i, f := range current {
			if f != entries[i].basis {
				clean = false
			}
		}
		if clean {
			break
		}
		base = current
	}
	if err := authz.permission(ctx); err != nil {
		return nil, err
	}
	rows := make([]row, len(entries))
	lines := make([]string, len(entries))
	for i, s := range entries {
		f := s.basis
		lines[i] = s.text
		rows[i] = row{"value": f.value, "name": f.alias, "attempts": s.attempts, "citation": row{"database": name, "entity": f.entity, "day": f.day, "claim": f.claim, "source": f.source}}
	}
	return &h.ActionResult{Success: true, Message: strings.Join(lines, "\n"), Data: result("facts", rows...)}, nil
}
