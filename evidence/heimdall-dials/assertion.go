package main

import (
	"regexp"
	"strings"
)

// A candidate is an attributed first-person clause, including modifiers.
// This small grammar deliberately leaves clauses outside its coverage in prose.
// "I" denotes a mention in this source, never a global identity.
var assertion = regexp.MustCompile(`(?i)(?:^|[.!,;]\s+)((?:(?:and |but |so |since |because |now |then |also )*)\b(i|we)((?:['’](?:ve|m|re|ll|d)| (?:have|had|did|do|am|are|was|were|will|can|could|would|should|might|may|must)(?:n['’]t)?)?(?: (?:never|not|only|already|still|recently|just|also|finally|probably|really|actually|previously|ever|now|always|sometimes))*) (saw|see|seen|heard|read|caught|said|told|think|thought|believe|remember|recall|went|took|met|got|made|need|want|plan|bought|sold|paid|spent|won|lost|found|have|been|had|feel|know|[a-z]{3,}(?:ed|ing)) ([^.,;!?\n]+))`)

func clauses(source, body string) []span {
	var out []span
	for _, ix := range assertion.FindAllStringSubmatchIndex(body, -1) {
		start, end := ix[2], ix[3]
		// Skip questions and numeric fragments split at decimal/group separators.
		if end < len(body) && (body[end] == '?' || end+1 < len(body) && body[end+1] >= '0' && body[end+1] <= '9') {
			continue
		}
		x := span{Source: source, Field: "clause", Value: body[start:end], Start: start, End: end,
			Lead: body[start:ix[4]], Subject: body[ix[4]:ix[5]], Modifiers: body[ix[6]:ix[7]],
			Predicate: body[ix[8]:ix[9]], Complement: body[ix[10]:ix[11]]}
		if strings.TrimSpace(x.Complement) != "" {
			out = append(out, x)
		}
	}
	return out
}

// Independently check the byte partition as well as the candidate grammar.
// This does not decide if the words are true or if two speakers agree.
func (x span) partition() bool {
	if x.Field != "clause" {
		return x.Lead+x.Subject+x.Modifiers+x.Predicate+x.Complement == ""
	}
	return x.Cue == "" && (strings.EqualFold(x.Subject, "i") || strings.EqualFold(x.Subject, "we")) &&
		x.Predicate != "" && strings.TrimSpace(x.Complement) != "" &&
		x.Lead+x.Subject+x.Modifiers+" "+x.Predicate+" "+x.Complement == x.Value
}
