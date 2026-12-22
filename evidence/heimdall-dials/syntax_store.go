package main

import (
	"encoding/json"
	"errors"
	h "github.com/orneryd/nornicdb/pkg/heimdall"
)

const attachParse = `MATCH (m:Statement {key:$key})
CREATE (m)-[:HAS_PARSE]->(v:ParsedReport {owner:$key,projection:$projection})
RETURN v.owner AS source`
const listParses = `MATCH (m:Statement)-[:HAS_PARSE]->(v:ParsedReport)
WHERE m.seq <= $cutoff
RETURN m.key AS source,v.owner AS owner,v.projection AS projection ORDER BY source`

func writeParse(s session, id, txt string) (row, error) {
	b, e := readBank()
	if e != nil {
		return nil, e
	}
	rec, e := b.parse(id, txt)
	if e != nil {
		return nil, e
	}
	raw, e := json.Marshal(rec)
	if e != nil {
		return nil, e
	}
	params := row{"key": id, "projection": string(raw)}
	wrote, e := s.query(attachParse, params)
	if e != nil || len(wrote) != 1 || wrote[0]["source"] != id {
		return nil, errors.New("failed parse write")
	}
	return row{"kind": "parse", "statement": attachParse, "params": params, "rows": wrote}, nil
}

func parseRows(raw []row) ([]parseRecord, error) {
	var records []parseRecord
	seen := map[string]bool{}
	for _, r := range raw {
		var v parseRecord
		if json.Unmarshal([]byte(text(r["projection"])), &v) != nil || v.ID == "" || seen[v.ID] || v.ID != r["owner"] || v.ID != r["source"] {
			return nil, errors.New("invalid parse binding")
		}
		seen[v.ID] = true
		records = append(records, v)
	}
	return records, nil
}

func (p *dials) expandSyntax(c h.ActionContext, s session, q string, cutoff any, initial []row) ([]row, row, error) {
	bank, e := readBank()
	if e != nil {
		return nil, nil, e
	}
	question, e := bank.parse("question", q)
	if e != nil {
		return nil, nil, e
	}
	detail := row{"question": question}
	if target(q) != "" {
		return initial, detail, nil
	}
	// The prototype scans authorized projections in one conversation. Keep
	// these candidate features out of the model input and response.
	got, e := s.run(listParses, row{"cutoff": cutoff})
	if e != nil {
		return nil, nil, e
	}
	records, e := parseRows(got.Rows)
	if e != nil {
		return nil, nil, e
	}
	lex, syn := indexParses(records).selectMore(question, initial)
	detail["query"], detail["indexHash"], detail["lexical"], detail["parsed"] = listParses, digest(records), lex, syn
	if len(syn) == 0 {
		return initial, detail, nil
	}
	ids := append(append([]string{}, lex...), syn...)
	hit, e := s.run(evidence, row{"keys": ids, "cutoff": cutoff})
	if e != nil {
		return nil, nil, e
	}
	batch := row{"final": hit}
	if e = p.project(c, batch, "both"); e != nil {
		return nil, nil, e
	}
	lookup := map[string]row{}
	for _, v := range batch["input"].([]row) {
		lookup[text(v["source"])] = v
	}
	for _, id := range ids {
		if lookup[id] == nil {
			return nil, nil, errors.New("missing ranked record")
		}
	}
	var extra []row
	for _, id := range syn {
		extra = append(extra, lookup[id])
	}
	all, e := extend(initial, extra)
	if e != nil {
		return nil, nil, e
	}
	// Keep the lexical counterfactual separate from the actual first read.
	detail["comparisonRead"] = batch
	return all, detail, nil
}
