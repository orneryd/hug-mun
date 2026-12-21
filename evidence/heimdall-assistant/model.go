// Package main exports a Heimdall subsystem. The model only selects a read plan.
package main

import (
	"crypto/sha256"
	"encoding/json"
	"errors"
	"fmt"
	"math"

	"strings"
)

const digest8 = "b44e22e79bd316f266dd9d04a0c04768b9c2a530cf48352887bb61e4287443cd"
const digest2 = "a61c35015c47a0d265f51b85c5121c166417d3257b98080a91bd235f78d65a9e"
const classes = 18

type vector struct {
	scale float64
	codes [classes]int8
}
type router struct {
	weights map[string]vector
	ops     [classes]string
	bits    int
}

func load(raw string) (*router, error) {
	sum := fmt.Sprintf("%x", sha256.Sum256([]byte(raw)))
	if sum != digest2 && sum != digest8 {
		return nil, errors.New("unknown assistant model digest")
	}
	var model struct {
		Format  string
		Bits    int
		Classes [classes]string
		Rows    map[string][]float64
	}
	if err := json.Unmarshal([]byte(raw), &model); err != nil {
		return nil, err
	}
	if model.Format != "hug-mun-router-v1" || len(model.Rows) == 0 {
		return nil, errors.New("invalid model format")
	}
	r := &router{make(map[string]vector, len(model.Rows)), model.Classes, model.Bits}
	for term, row := range model.Rows {
		if len(row) != classes+1 {
			return nil, errors.New("invalid feature")
		}
		v := vector{scale: row[0]}
		for i, x := range row[1:] {
			v.codes[i] = int8(x)
		}
		r.weights[term] = v
	}
	return r, nil
}

func (r *router) choose(text string) string {
	text = strings.ReplaceAll(strings.ReplaceAll(strings.ToLower(text), "[term]", " "), "[date]", " datevalue ")
	var scores [classes]float64
	add := func(k string, a float64) {
		if v, ok := r.weights[k]; ok {
			x := a * v.scale
			for i, c := range v.codes {
				scores[i] += x * float64(c)
			}
		}
	}
	prev := ""
	for i := 0; i < len(text); {
		if text[i] < 'a' || text[i] > 'z' {
			i++
			continue
		}
		start := i
		for i < len(text) && text[i] >= 'a' && text[i] <= 'z' {
			i++
		}
		w := text[start:i]
		add(w, 1)
		if prev != "" {
			add(prev+" "+w, 0.6)
		}
		prev = w
		s := "^" + w + "$"
		for _, n := range []int{3, 4} {
			for i := 0; i+n <= len(s); i++ {
				add("~"+s[i:i+n], 0.22)
			}
		}
	}
	top, op := 0.0, "clarify"
	for i, s := range scores {
		if s > top && !math.IsNaN(s) {
			top, op = s, r.ops[i]
		}
	}
	return op
}
