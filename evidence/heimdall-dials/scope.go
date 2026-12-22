// SÁGA candidate e78ff10, followup/policy.go.txt and value_request/fit_request.py.
package main

import (
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"os"
	"regexp"
	"strings"
)

type head struct {
	Bits    int
	Classes []string
	Words   map[string][]float64
	Rank    [][]float64
}

var letters = regexp.MustCompile("[a-z]+")

func (h head) route(mode, q string) string {
	var x [3]float64
	add := func(k string, v float64) {
		if a := h.Words[k]; len(a) > 0 {
			for i := range x {
				x[i] += v * a[0] * a[i+1]
			}
		}
	}
	add("!"+mode, 1.25)
	add("!bias", .45)
	prev := ""
	for _, w := range letters.FindAllString(strings.ToLower(q), -1) {
		add(w, 1)
		add(mode+":"+w, .45)
		if prev != "" {
			add(prev+" "+w, .7)
		}
		prev = w
		t := "^" + w + "$"
		for _, n := range []int{3, 4} {
			for i := 0; i+n <= len(t); i++ {
				add("~"+t[i:i+n], .19)
			}
		}
	}
	best := 0
	for i := range x {
		if x[i] > x[best] {
			best = i
		}
	}
	return h.Classes[best]
}

func (h *head) load() error {
	b, err := os.ReadFile(os.Getenv("DIAL_SCOPE"))
	if err != nil {
		return err
	}
	if fmt.Sprintf("%x", sha256.Sum256(b)) != "f35f1afeca44cf52a7eed77352a6ca481166d105ffee10a7ca46918a7dc083a7" {
		return fmt.Errorf("unexpected request weights")
	}
	return json.Unmarshal(b, h)
}

var boundary = regexp.MustCompile(`(?i)[,;:.!?]|\b(?:but|however|then|instead give|instead show)\b`)
var exclude = regexp.MustCompile(`(?i)\b(?:without|excluding|omit|except for|instead of|rather than|leave out|not|no)\b`)
var exception = regexp.MustCompile(`(?i)^\s+(?:only|just|longer)\b`)
var english = regexp.MustCompile(`[a-zA-Z]+`)

func scoped(q string) string {
	var fields []string
	a := 0
	for _, pair := range append(boundary.FindAllStringIndex(q, -1), []int{len(q), len(q)}) {
		chunk := q[a:pair[0]]
		for _, ix := range exclude.FindAllStringIndex(chunk, -1) {
			if !exception.MatchString(chunk[ix[1]:]) {
				chunk = chunk[:ix[0]] + " excluded " + english.ReplaceAllString(chunk[ix[1]:], "omit$0")
				break
			}
		}
		fields = append(fields, chunk, q[pair[0]:pair[1]])
		a = pair[1]
	}
	return strings.Join(fields, " ")
}
