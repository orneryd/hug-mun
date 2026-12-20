package main

import (
	"context"

	"github.com/orneryd/nornicdb/pkg/storage"
)

// Only the operations used by the embedded publication fixture are defined.
// Leave the rest nil so a new method cannot silently write outside the tx.
type queueView struct {
	schema *storage.SchemaManager
	storage.Engine
	tx *storage.BadgerTransaction
}

func (w queueView) CreateNode(c context.Context, n *storage.Node) (storage.NodeID, error) {
	return w.tx.CreateNode(c, n)
}
func (w queueView) GetNode(c context.Context, id storage.NodeID) (*storage.Node, error) {
	return w.tx.GetNode(c, id)
}
func (w queueView) CreateEdge(c context.Context, e *storage.Edge) error { return w.tx.CreateEdge(c, e) }
func (w queueView) GetEdge(c context.Context, id storage.EdgeID) (*storage.Edge, error) {
	return w.tx.GetEdge(c, id)
}
func (w queueView) UpdateEdge(c context.Context, u storage.EdgeUpdateRequest) error {
	return w.tx.UpdateEdge(c, u)
}
func (w queueView) ReadAdjacentEdges(c context.Context, r storage.AdjacentEdgeRead) ([]*storage.Edge, error) {
	return w.tx.ReadEdges(c, r)
}

func atomicWrite(g storage.Engine, work func(storage.Engine)) {
	ns := g.(*storage.NamespacedEngine)
	tx, err := ns.GetInnerEngine().(*storage.BadgerEngine).BeginTransaction(ctx, storage.OrdinaryBegin)
	check(err)
	defer tx.Rollback()
	check(tx.SetNamespace(ns.Namespace()))
	work(storage.NewNamespacedEngine(queueView{tx: tx, schema: ns.GetSchema()}, ns.Namespace()))
	check(tx.Commit())
}

func resolve(g storage.Engine, id string, d int) {
	atomicWrite(g, func(view storage.Engine) { decide(view, id, d) })
}
func (w queueView) GetSchema() *storage.SchemaManager { return w.schema }
