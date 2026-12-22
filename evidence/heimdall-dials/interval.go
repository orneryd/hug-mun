package main

import (
	"regexp"
	"strconv"
	"strings"
	"time"
)

// An address in the claim must match its own refs, not just another row
// somewhere in the retrieved context. Preserve case-sensitive codes in quotes.
func linked(c claim) bool {
	for _, token := range inTextID.FindAllString(c.Text, -1) {
		found := false
		for _, ref := range c.Refs {
			if token == ref.ID {
				found = true
				break
			}
			if token == strings.ToUpper(token) {
				for _, literal := range word.FindAllString(ref.Quote, -1) {
					if token == literal {
						found = true
						break
					}
				}
			}
		}
		if !found {
			return false
		}
	}
	return true
}

var elapsedRequest = regexp.MustCompile(`(?i)\b(?:how (?:many (?:calendar )?(?:days|weeks|months|years)|long)|elapsed|time (?:between|difference))\b`)
var exactDuration = regexp.MustCompile(`(?i)\b([0-9]+) (?:full )?(days?|weeks?|months?|years?)\b`)
var writtenDate = regexp.MustCompile(`(?i)\b(?:(?:January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}(?:,? \d{4})?|\d{4}-\d\d-\d\d)\b`)

// Conservative diagnostic for explicit calendar differences only. Both
// dates must appear in the citations for the quantitative claim. No rounding,
// assumed year, partial month or whole-day conversion from a timestamp.
func intervalOK(q string, cs []claim) bool {
	if !elapsedRequest.MatchString(q) {
		return true
	}
	verified := false
	for _, c := range cs {
		amounts := exactDuration.FindAllStringSubmatchIndex(c.Text, -1)
		if len(amounts) == 0 {
			continue
		}
		if len(amounts) != 1 {
			return false
		}
		idx := amounts[0]
		if idx[0] > 0 && strings.ContainsAny(c.Text[idx[0]-1:idx[0]], ".,-") {
			return false
		}
		n, e := strconv.ParseInt(c.Text[idx[2]:idx[3]], 10, 64)
		if e != nil {
			return false
		}
		unit := strings.TrimSuffix(strings.ToLower(c.Text[idx[4]:idx[5]]), "s")
		var dates []time.Time
		for _, ref := range c.Refs {
			for _, value := range writtenDate.FindAllString(ref.Quote, -1) {
				date, e := time.Parse("January 2 2006", strings.ReplaceAll(value, ",", ""))
				if e != nil {
					date, e = time.Parse(time.DateOnly, value)
				}
				if e != nil {
					return false
				}
				dates = append(dates, date)
			}
		}
		if len(dates) != 2 {
			return false
		}
		a, b := dates[0], dates[1]
		if b.Before(a) {
			a, b = b, a
		}
		days := (b.Unix() - a.Unix()) / 86400
		switch unit {
		case "day":
			verified = days == n
		case "week":
			verified = days%7 == 0 && days/7 == n
		case "month":
			verified = a.Day() == b.Day() && int64(12*(b.Year()-a.Year())+int(b.Month())-int(a.Month())) == n
		case "year":
			verified = a.Day() == b.Day() && a.Month() == b.Month() && int64(b.Year()-a.Year()) == n
		}
		if !verified {
			return false
		}
	}
	return verified
}
