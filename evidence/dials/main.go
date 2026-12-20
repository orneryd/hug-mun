// Package main implements a read-only scoring plugin for a temporary NornicDB.
package main

import (
	"errors"
	"math"
)

type functions struct{}

// Plugin is the function provider discovered by NornicDB's .so loader.
var Plugin functions

func (functions) Name() string    { return "hugmun" }
func (functions) Version() string { return "0.1.0" }
func (functions) Type() string    { return "function" }
func (functions) Functions() map[string]any {
	return map[string]any{"channels": channels, "dials": dials}
}

func bounded(x []float64, limit float64) bool {
	for _, v := range x {
		if math.IsNaN(v) || math.Abs(v) > limit {
			return false
		}
	}
	return true
}
func dot(x, y []float64) float64 {
	var s float64
	for i, v := range x {
		s += v * y[i]
	}
	return s
}
func normalize(x []float64) bool {
	n := math.Sqrt(dot(x, x))
	if n == 0 {
		return false
	}
	for i := range x {
		x[i] /= n
	}
	return true
}
func split(x []float64) ([3][]float64, []float64, int) {
	var f [3][]float64
	d := len(x) / 3
	sum := make([]float64, d)
	active := 0
	for i := range f {
		f[i] = append([]float64(nil), x[i*d:(i+1)*d]...)
		if normalize(f[i]) {
			active++
		}
		for j, v := range f[i] {
			sum[j] += v
		}
	}
	normalize(sum)
	return f, sum, active
}

// channels computes pooled, aligned and attention scores and the three aligned cosines.
// Each input consists of three equal length vectors, zero-filled for absent fields.
func channels(query, source []float64) ([]float64, error) {
	if len(query) == 0 || len(query) > 3*4096 || len(query)%3 != 0 || len(query) != len(source) || !bounded(query, 1e6) || !bounded(source, 1e6) {
		return nil, errors.New("expected two finite three-field frames")
	}
	q, qs, n := split(query)
	x, xs, _ := split(source)
	result := make([]float64, 6)
	if n == 0 {
		return result, nil
	}
	result[0] = dot(qs, xs)
	scale := math.Sqrt(float64(len(x[0])))
	for i, row := range x {
		if dot(row, row) == 0 {
			continue
		}
		result[3+i] = dot(q[i], row)
		result[1] += result[3+i] / float64(n)
		mix := append([]float64(nil), row...)
		var weights [3]float64
		var total float64
		for j, v := range x {
			if i != j && dot(v, v) > 0 {
				weights[j] = math.Exp(scale * dot(row, v))
				total += weights[j]
			}
		}
		if total > 0 {
			for j, w := range weights {
				if w == 0 {
					continue
				}
				for k, v := range x[j] {
					mix[k] += v * (w / total)
				}
			}
			normalize(mix)
		}
		result[2] += dot(q[i], mix) / float64(n)
	}
	return result, nil
}

// dials returns RRF, additive and gated logits followed by field weights.
// Missing rank zero gives no vote. A logit is never a claim of fact.
func dials(sim, ranks, context, params []float64) ([]float64, error) {
	if len(sim) != 3 || len(ranks) != 4 || len(context) != 2 || len(params) != 19 || !bounded(sim, 1.000001) || !bounded(context, 1) || !bounded(params, 100) {
		return nil, errors.New("invalid dial inputs")
	}
	var rrf float64
	for _, r := range ranks {
		if !(r >= 0 && r <= 1e6 && r == math.Trunc(r)) {
			return nil, errors.New("invalid rank")
		}
		if r > 0 {
			rrf += 1 / (60 + r)
		}
	}
	x := []float64{sim[0], sim[1], sim[2], context[0], context[1], rrf * 61 / 4}
	a := make([]float64, 3)
	var total float64
	for i, v := range sim {
		a[i] = math.Exp(params[12+i] + params[15+i]*v)
		total += a[i]
	}
	for i := range a {
		a[i] /= total
	}
	return []float64{rrf, dot(params[:6], x), dot(params[6:12], x) + params[18]*dot(a, sim), a[0], a[1], a[2]}, nil
}

func main() {}
