//go:build hugmunlive

package main

import (
	"fmt"
	"math"
	"strings"
)

// A tiny conditional bigram decoder for the answer surface. The router chooses
// the read. This head learns only abstract token order, never a stored literal.
// Date, value and source are atomic copy tokens in the local vocabulary.
type symbol uint8

const (
	start symbol = iota
	hold
	status
	dated
	dateSlot
	valueSlot
	openCitation
	sourceSlot
	endCitation
	vocab
)

type tokenRow struct {
	codes [vocab]int8
	scale float64
}
type language [vocab]tokenRow

// Estimate conditional probabilities from abstract response forms. Quantize
// each row by its maximum. Omit unsupported transitions even if rounding ties.
func trainSurface(bits int, historical bool) language {
	var counts [vocab][vocab]int
	short := []symbol{status, valueSlot, openCitation, sourceSlot, endCitation}
	long := []symbol{dated, dateSlot, valueSlot, openCitation, sourceSlot, endCitation}
	primary := short
	if historical {
		primary = long
	}
	for _, sequence := range [][]symbol{short, long, primary, {hold}} {
		prev := start
		for _, next := range sequence {
			counts[prev][next]++
			prev = next
		}
	}
	var weights language
	steps := 127
	if bits == 2 {
		steps = 1
	}
	for prev, row := range counts {
		sum, peak := 0, 0
		for _, n := range row {
			sum += n
			peak = max(peak, n)
		}
		if sum == 0 {
			continue
		}
		weights[prev].scale = float64(peak) / float64(sum*steps)
		for next, n := range row {
			// Strict threshold keeps the majority transition for ternary rows.
			weights[prev].codes[next] = int8(math.Ceil(float64(n*steps)/float64(peak) - 0.5))
		}
	}
	return weights
}

var surfaces = [2][2]language{
	{trainSurface(8, false), trainSurface(8, true)},
	{trainSurface(2, false), trainSurface(2, true)},
}

// next masks factual tokens without support. The fixed logit vote is applied
// only at the initial answer/hold decision. It never resolves a conflict.
func (m *language) next(prev symbol, authorized bool) symbol {
	if !authorized {
		return hold
	}
	best, score := hold, math.Inf(-1)
	for next := symbol(1); next < vocab; next++ {
		weight := m[prev].codes[next]
		if weight <= 0 {
			continue
		}
		logit := math.Log(float64(weight) * m[prev].scale)
		if prev == start && next != hold {
			logit += 4
		}
		if logit > score {
			best, score = next, logit
		}
	}
	return best
}
func surface(bits int, q string) *language {
	b, d := 0, 0
	if bits == 2 {
		b = 1
	}
	if strings.Contains(slot.ReplaceAllStringFunc(q, func(s string) string {
		if s[0] == '"' {
			return ""
		}
		return "[date]"
	}), "[date]") {
		d = 1
	}
	return &surfaces[b][d]
}
func (f fact) emit(tok symbol) string {
	switch tok {
	case status:
		return "Status "
	case dated:
		return "As of "
	case dateSlot:
		return f.day + " "
	case valueSlot:
		return fmt.Sprintf("%q", f.value)
	case openCitation:
		return " ["
	case sourceSlot:
		return fmt.Sprintf("%q", f.source)
	case endCitation:
		return "]\n"
	}
	return ""
}
