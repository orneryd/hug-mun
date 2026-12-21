package main

import (
	"errors"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
	"sync/atomic"
	"time"
)

// Plugin is the symbol read by Heimdall's native plugin loader.
var Plugin assistant
var _ h.HeimdallPlugin = &Plugin

type assistant struct {
	model   atomic.Pointer[router]
	stopped atomic.Bool
	running atomic.Bool
}

func (*assistant) Name() string    { return "hugmun" }
func (*assistant) Type() string    { return "heimdall" }
func (*assistant) Version() string { return "0.2.0" }
func (*assistant) Description() string {
	return "Read typed graph records with a local operation model"
}
func (p *assistant) Initialize(ctx h.SubsystemContext) error {
	if p.stopped.Load() {
		return errors.New("stopped")
	}
	r, err := load(artifact)
	if err != nil {
		return err
	}
	if ctx.Context != nil && ctx.Context.Err() != nil {
		return ctx.Context.Err()
	}
	if p.stopped.Load() {
		return errors.New("stopped")
	}
	p.model.Store(r)
	return nil
}
func (p *assistant) Start() error {
	if p.stopped.Load() || p.model.Load() == nil {
		return errors.New("assistant unavailable")
	}
	p.running.Store(true)
	return nil
}
func (p *assistant) Stop() error     { p.stopped.Store(true); return nil }
func (p *assistant) Shutdown() error { p.Stop(); p.model.Store(nil); return nil }
func (p *assistant) Status() h.SubsystemStatus {
	if p.stopped.Load() {
		return h.StatusStopped
	}
	if p.running.Load() {
		return h.StatusRunning
	}
	if p.model.Load() != nil {
		return h.StatusReady
	}
	return h.StatusUninitialized
}
func (p *assistant) Health() h.SubsystemHealth {
	s := p.Status()
	return h.SubsystemHealth{Status: s, Healthy: s == h.StatusRunning, LastCheck: time.Now()}
}
func (p *assistant) Metrics() map[string]any {
	if r := p.model.Load(); r != nil {
		return map[string]any{"features": len(r.weights), "bits": r.bits}
	}
	return nil
}
func (*assistant) Config() map[string]any         { return nil }
func (*assistant) Configure(map[string]any) error { return errors.New("fixed configuration") }
func (*assistant) ConfigSchema() map[string]any {
	return map[string]any{"type": "object", "additionalProperties": false}
}
func (p *assistant) Summary() string                   { return p.Description() }
func (*assistant) RecentEvents(int) []h.SubsystemEvent { return nil }

// Set during package initialization only by the opt-in generation build.
var registerGeneration func(*assistant, map[string]h.ActionFunc)

func (p *assistant) Actions() map[string]h.ActionFunc {
	actions := map[string]h.ActionFunc{"ask": {Description: "Read a named graph entity. Quote names in the question. Optional subject supplies a previous alias for a follow-up.", Category: "query", Handler: p.ask, InputSchema: []byte(`{"type":"object","required":["question"],"properties":{"question":{"type":"string","maxLength":1024},"subject":{"type":"string","maxLength":256}},"additionalProperties":false}`)}}
	if registerGeneration != nil {
		registerGeneration(p, actions)
	}
	return actions
}
