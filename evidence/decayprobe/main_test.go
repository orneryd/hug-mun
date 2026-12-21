package main

import (
	"bytes"
	"strings"
	"testing"
)

func TestLabelBinding(t *testing.T) {
	var out bytes.Buffer
	if err := writeTable(t.Context(), &out); err != nil {
		t.Fatal(err)
	}
	rows := strings.Split(strings.TrimSpace(out.String()), "\n")
	if len(rows) != 258 {
		t.Fatal(len(rows))
	}
	for index, expected := range map[int]string{1: "0,1.000000000000", 65: "64,0.500000000000", 257: "256,0.250000000000"} {
		if got := rows[index]; got != expected+",1.000000000000,1.000000000000" {
			t.Fatal(got)
		}
	}
}
