// Native dials plugin for isolated Heimdall research databases.
package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"github.com/orneryd/nornicdb/pkg/auth"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"io"
	"net/http"
	"os"
	"strings"
	"sync/atomic"
	"time"
)

type row = map[string]any
type dials struct {
	state atomic.Int32
	db    h.DatabaseRouter
	scope head
}

type entry struct{ *dials }

var Plugin = entry{new(dials)}
var _ h.HeimdallPlugin = &Plugin

func (*dials) Name() string    { return "dials" }
func (*dials) Type() string    { return "heimdall" }
func (*dials) Version() string { return "0.1.0" }
func (*dials) Description() string {
	return "Find statements by hybrid rank, guided links and report order"
}
func (p *dials) Initialize(c h.SubsystemContext) error {
	if c.Context == nil || c.Context.Err() != nil || !p.state.CompareAndSwap(0, 1) {
		return errors.New("initialization refused")
	}
	p.db = c.Database
	if os.Getenv("DIAL_SCOPE") != "" {
		return p.scope.load()
	}
	return nil
}
func (p *dials) Start() error {
	if !p.state.CompareAndSwap(1, 2) {
		return errors.New("not ready")
	}
	return nil
}
func (p *dials) Stop() error     { p.state.Store(3); return nil }
func (p *dials) Shutdown() error { return p.Stop() }
func (p *dials) Status() h.SubsystemStatus {
	return []h.SubsystemStatus{h.StatusUninitialized, h.StatusReady, h.StatusRunning, h.StatusStopped}[p.state.Load()]
}
func (p *dials) Health() h.SubsystemHealth {
	return h.SubsystemHealth{Status: p.Status(), Healthy: p.Status() == h.StatusRunning, LastCheck: time.Now()}
}
func (*dials) Metrics() row                        { return nil }
func (*dials) Config() row                         { return nil }
func (*dials) Configure(row) error                 { return errors.New("host configured") }
func (*dials) ConfigSchema() row                   { return row{"type": "object", "additionalProperties": false} }
func (p *dials) Summary() string                   { return p.Description() }
func (*dials) RecentEvents(int) []h.SubsystemEvent { return nil }
func (p *dials) Actions() map[string]h.ActionFunc {
	return map[string]h.ActionFunc{
		"search": {Description: "Find evidence in this database", Category: "query", Handler: p.search, InputSchema: []byte(`{"type":"object","required":["question"],"properties":{"question":{"type":"string"},"cutoff":{"type":"integer"}},"additionalProperties":false}`)},
		"ingest": {Description: "Import an ordered stream into a new statement graph", Category: "write", Handler: p.ingest, InputSchema: []byte(`{"type":"object","required":["messages"],"properties":{"messages":{"type":"array","items":{"type":"object"}}},"additionalProperties":false}`)},
	}
}

type session struct {
	c    h.ActionContext
	name string
}

func (p *dials) open(c h.ActionContext, write bool) (session, error) {
	if p.Status() != h.StatusRunning || c.Context == nil || c.Database == nil || c.ResolvedAccess == nil || c.DatabaseAccessMode == nil {
		return session{}, errors.New("caller unavailable")
	}
	name, err := c.Database.ResolveDatabase(c.Database.DefaultDatabaseName())
	if err != nil {
		return session{}, err
	}
	accessible, readable := auth.ResolveDatabaseReadAccess(c.DatabaseAccessMode, c.ResolvedAccess, name)
	if !accessible || !readable || write && !c.ResolvedAccess(name).Write {
		return session{}, errors.New("caller denied")
	}
	return session{c, name}, nil
}
func (s session) query(stmt string, args row) ([]row, error) {
	return s.c.Database.Query(s.c.Context, s.name, stmt, args)
}
func embed(ctx context.Context, texts []string) ([][]float64, error) {
	endpoint := os.Getenv("DIAL_BGE_URL")
	if endpoint == "" {
		return nil, errors.New("configure BGE-M3 endpoint")
	}
	data, _ := json.Marshal(row{"model": "bge-m3", "input": texts})
	req, err := http.NewRequestWithContext(ctx, "POST", endpoint, bytes.NewReader(data))
	if err != nil {
		return nil, err
	}
	req.Header.Set("Content-Type", "application/json")
	client := http.Client{Timeout: 60 * time.Second, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	res, err := client.Do(req)
	if err != nil {
		return nil, errors.New("BGE-M3 unavailable")
	}
	defer res.Body.Close()
	if res.StatusCode != 200 {
		return nil, fmt.Errorf("embedding status %d", res.StatusCode)
	}
	var batch struct {
		Model string
		Data  []struct {
			Index     int
			Embedding []float64
		}
	}
	err = json.NewDecoder(io.LimitReader(res.Body, 8<<20)).Decode(&batch)
	if err != nil || batch.Model != "bge-m3" || len(batch.Data) != len(texts) {
		return nil, errors.New("wrong embedding response")
	}
	vecs := make([][]float64, len(texts))
	for _, v := range batch.Data {
		if v.Index < 0 || v.Index >= len(vecs) || vecs[v.Index] != nil || len(v.Embedding) != 1024 {
			return nil, errors.New("wrong embedding index or dimensions")
		}
		vecs[v.Index] = v.Embedding
	}
	return vecs, nil
}
func number(v any) (int, error) {
	switch n := v.(type) {
	case int:
		return n, nil
	case int64:
		return int(n), nil
	case float64:
		if float64(int(n)) == n {
			return int(n), nil
		}
	}
	return 0, errors.New("expected integer position")
}
func text(v any) string { a, _ := v.(string); return strings.TrimSpace(a) }
