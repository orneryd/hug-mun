// Package attested maps immutable report IDs to independently recorded origins.
// This experimental application accepts links from a trusted writer only.
package attested

import (
	"context"
	"fmt"
	"slices"
	"strings"

	"github.com/orneryd/nornicdb/experiments/evidence/support"
	nd "github.com/orneryd/nornicdb/pkg/nornicdb"
)

type binding struct {
	Report string `cypher:"reportId"`
	Origin string `cypher:"originId"`
}

// Resolve returns a copy of a claim's active reports with origin labels replaced
// by the unique recorded source of each report. Missing and ambiguous links
// leave the origin unknown. For example, Resolve(ctx, db, "alarm", 4, reports)
// uses only links available by recording tick 4. Never reuse a report ID for
// another observation. Both endpoints must belong to the requested claim.
func Resolve(ctx context.Context, db *nd.DB, claim string, known int64, reports []support.Report) ([]support.Report, error) {
	if strings.TrimSpace(claim) == "" {
		return nil, fmt.Errorf("missing claim")
	}
	r, err := nd.ExecuteCypherTyped[binding](db, ctx, `MATCH (r:Report)-[p:OBSERVED_BY]->(s:Source)
 WHERE r.claimId = $claim AND s.claimId = $claim AND p.recorded <= $known
 RETURN r.reportId AS reportId, s.originId AS originId`, map[string]any{"claim": claim, "known": known})
	if err != nil {
		return nil, err
	}
	origins := map[string]string{}
	for _, b := range r.Rows {
		if strings.TrimSpace(b.Report) == "" || strings.TrimSpace(b.Origin) == "" || strings.TrimSpace(b.Origin) != b.Origin {
			return nil, fmt.Errorf("invalid provenance link")
		}
		if old, ok := origins[b.Report]; ok && old != b.Origin {
			origins[b.Report] = ""
		} else {
			origins[b.Report] = b.Origin
		}
	}
	out := slices.Clone(reports)
	for i := range out {
		out[i].Origin = origins[out[i].ID]
	}
	return out, nil
}
