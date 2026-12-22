package main

import (
	"context"
	"encoding/json"
	"errors"
	"github.com/orneryd/nornicdb/pkg/auth"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"os"
	"strings"
)

type recording struct {
	h.DatabaseRouter
	calls []call
}

func (r *recording) Query(ctx context.Context, db, stmt string, params row) ([]row, error) {
	rows, err := r.DatabaseRouter.Query(ctx, db, stmt, params)
	if err == nil {
		r.calls = append(r.calls, call{stmt, params, rows})
	}
	return rows, err
}

// Respond handles a single non-streaming experiment request under the HTTP principal.
func (p *dials) Respond(ctx context.Context, prompt string) (string, error) {
	_, body, ok := strings.Cut(prompt, "DIAL {")
	var req struct {
		Arm    string
		Params row
	}
	if !ok || json.NewDecoder(strings.NewReader("{"+body)).Decode(&req) != nil {
		return "", errors.New("expected DIAL request")
	}
	c := h.ActionContext{Context: ctx, Database: p.db, DatabaseAccessMode: h.DatabaseAccessModeFromContext(ctx), ResolvedAccess: h.ResolvedAccessResolverFromContext(ctx), PrincipalRoles: auth.RequestPrincipalRolesFromContext(ctx), Params: req.Params}
	out, err := p.answer(c, req.Arm)
	if err != nil {
		if err.Error() == "caller denied" {
			return `{"error":"caller denied"}`, nil
		}
		return "", err
	}
	data, err := json.Marshal(out)
	return string(data), err
}
func (p *dials) answer(c h.ActionContext, arm string) (row, error) {
	view := ""
	if os.Getenv("DIAL_VIEWS") == "1" && arm != "search" && arm != "ingest" {
		arm, view, _ = strings.Cut(arm, "-")
		if view != "raw" && view != "fields" && view != "both" {
			return nil, errors.New("expected explicit view")
		}
	}
	op := "search"
	switch arm {
	case "ingest":
		op = arm
	case "search", "saga", "luna":
	case "recheck", "plans":
		if view != "both" {
			return nil, errors.New("requires both views")
		}
	default:
		return nil, errors.New("unknown arm")
	}
	res, err := h.ExecuteAction("heimdall_dials_"+op, c)
	if err != nil {
		return nil, err
	}
	if !res.Success {
		return nil, errors.New("dials failed")
	}
	out := res.Data
	if arm == op {
		return out, nil
	}
	q := text(c.Params["question"])
	out["arm"] = arm

	if view != "" {
		if e := p.project(c, out, view); e != nil {
			return nil, e
		}
	}
	if arm == "plans" {
		return p.plans(c, q, out)
	}
	if arm == "recheck" {
		return p.recheck(c, q, out)
	}
	if arm == "luna" {
		out["instructions"] = instruction
		if view != "" {
			out["instructions"] = viewInstruction
		}
		return p.luna(c, q, out)
	}
	if p.scope.Bits != 2 {
		return nil, errors.New("missing scoped selector")
	}
	mode := p.scope.route("ordinary", scoped(q))
	out["scope"] = mode
	trace := &recording{DatabaseRouter: c.Database}
	c.Database = trace
	c.Params = row{"questions": []any{q}}
	generated, err := h.ExecuteAction("heimdall_hugmun_generate", c)
	if err != nil {
		return nil, err
	}

	out["generation"] = generated.Data
	out["message"] = generated.Message
	// Scope is a separate experimental decision. It can request a verified
	// readback of original statements. It cannot authorize a new claim.
	if mode == "evidence" && generated.Data["result"] != "facts" {
		s, err := p.open(c, false)
		if err != nil {
			return nil, err
		}
		first := out["final"].(call)
		readback, err := s.run(evidence, first.Params)
		if err != nil {
			return nil, err
		}
		before, err := json.Marshal(first.Rows)
		if err != nil {
			return nil, err
		}
		after, err := json.Marshal(readback.Rows)
		if err != nil || string(before) != string(after) {
			return nil, errors.New("unstable read")
		}
		out["readback"] = readback
	}
	if view != "" {
		if err := p.report(c, out, q); err != nil {
			return nil, err
		}
	}
	out["sagaReads"] = trace.calls
	return out, nil
}
