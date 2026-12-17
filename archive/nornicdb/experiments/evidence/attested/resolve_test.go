package attested

import (
	"fmt"
	"testing"

	"github.com/orneryd/nornicdb/experiments/evidence/history"
	"github.com/orneryd/nornicdb/experiments/evidence/impact"
	"github.com/orneryd/nornicdb/experiments/evidence/support"
	nd "github.com/orneryd/nornicdb/pkg/nornicdb"
	"github.com/stretchr/testify/require"
)

func openStore(t *testing.T) *nd.DB {
	t.Helper()
	cfg := nd.DefaultConfig()
	cfg.Database.AsyncWritesEnabled = false
	cfg.Database.EncryptionMode = "plaintext"
	db, e := nd.Open(t.TempDir(), cfg)
	require.NoError(t, e)
	t.Cleanup(func() { require.NoError(t, db.Close()) })
	return db
}
func add(t *testing.T, db *nd.DB, claim, id string, source bool) string {
	t.Helper()
	label, field := "Report", "reportId"
	if source {
		label, field = "Source", "originId"
	}
	k := claim + "-" + label + "-" + id
	_, err := db.CreateNodeWithID(t.Context(), k, []string{label}, map[string]any{"claimId": claim, field: id})
	require.NoError(t, err)
	return k
}
func link(t *testing.T, db *nd.DB, report, origin string, tick int64) {
	t.Helper()
	_, err := db.CreateEdge(t.Context(), report, origin, "OBSERVED_BY", map[string]any{"recorded": tick})
	require.NoError(t, err)
}
func TestProvenanceAndDependencies(t *testing.T) {
	db := openStore(t)
	ctx := t.Context()
	x := add(t, db, "alarm", "x", true)
	y := add(t, db, "alarm", "y", true)
	foreign := add(t, db, "other", "x", true)
	for _, id := range []string{"a", "b", "c"} {
		err := history.Append(ctx, db, history.Version{Claim: "alarm", Report: id, Origin: "unverified", Stance: "support", Start: 1, Stop: 90, Recorded: 1})
		require.NoError(t, err)
		r := add(t, db, "alarm", id, false)
		link(t, db, r, foreign, 1)
		if id == "c" {
			link(t, db, r, y, 2)
			link(t, db, r, x, 3)
			link(t, db, r, y, 3)
		} else {
			link(t, db, r, x, 1)
			link(t, db, r, x, 1)
		}
	}
	link(t, db, add(t, db, "other", "a", false), y, 1)
	for _, cut := range []int64{1, 2, 3, 1} {
		versions, err := history.At(ctx, db, "alarm", 5, cut)
		require.NoError(t, err)
		require.Len(t, versions, 3)
		var raw []support.Report
		for _, v := range versions {
			raw = append(raw, support.Report{ID: v.Report, Origin: v.Origin})
		}
		resolved, err := Resolve(ctx, db, "alarm", cut, raw)
		require.NoError(t, err)
		require.Equal(t, "unverified", raw[0].Origin)
		d, err := support.Summarize(resolved, 2)
		require.NoError(t, err)
		require.Equal(t, cut == 2, d.Eligible)
		require.Equal(t, cut != 2, d.Review)
		held, err := impact.Evaluate(map[string]bool{"alarm": d.Eligible}, map[string][]string{"visit": {"alarm"}})
		require.NoError(t, err)
		if cut == 2 {
			require.Empty(t, held["visit"])
			require.Equal(t, []string{"x", "y"}, d.Supporting)
		} else {
			require.Equal(t, []string{"alarm"}, held["visit"])
			require.Equal(t, []string{"c"}, d.Unresolved)
		}
	}
	_, e := Resolve(ctx, db, "", 1, nil)
	require.Error(t, e)
	link(t, db, add(t, db, "alarm", "bad", false), add(t, db, "alarm", " ", true), 4)
	_, e = Resolve(ctx, db, "alarm", 4, nil)
	require.Error(t, e)
}

// The graph provides extra information. Vary the declared labels without
// changing the independent observations. A bad registration is tested separately.
func TestOriginGrid(t *testing.T) {
	ctx := t.Context()
	db := openStore(t)
	cases, checks := 0, 0
	for count := 1; count <= 3; count++ {
		for sessions := 1; sessions <= 3; sessions++ {
			for _, copies := range []int{1, 5} {
				for late := 0; late <= 1; late++ {
					cases++
					claim := fmt.Sprint(cases)
					var source []string
					for o := range count {
						source = append(source, add(t, db, claim, fmt.Sprint(o), true))
					}
					for s := range sessions {
						for o := range count {
							for c := range copies {
								id := fmt.Sprintf("r%d.%d.%d", s, o, c)
								link(t, db, add(t, db, claim, id, false), source[o], 1)
							}
						}
					}
					for _, tick := range []int64{1, 2} {
						for _, mode := range []string{"clean", "missing-first", "split-by-session", "merge-first-two", "all-missing"} {
							var rows []support.Report
							for s := range sessions {
								for o := range count {
									for c := range copies {
										origin := fmt.Sprint(o)
										switch {
										case mode == "all-missing" || mode == "missing-first" && o == 0:
											origin = ""
										case mode == "split-by-session":
											origin = fmt.Sprintf("%d/%d", o, s)
										case mode == "merge-first-two" && o == 0:
											origin = "1"
										}
										rows = append(rows, support.Report{ID: fmt.Sprintf("r%d.%d.%d", s, o, c), Origin: origin})
									}
								}
							}
							dispute := late == 1 && tick == 2
							if dispute {
								rows = append(rows, support.Report{ID: "dispute", Disputes: true})
							}
							resolved, err := Resolve(ctx, db, claim, tick, rows)
							require.NoError(t, err)
							d, err := support.Summarize(resolved, 2)
							require.NoError(t, err)
							require.Len(t, d.Supporting, count)
							require.Equal(t, count >= 2 && !dispute, d.Eligible)
							require.Equal(t, dispute, d.Review)
							checks++
						}
					}
				}
			}
		}
	}
	require.Equal(t, 360, checks)
	t.Logf("%d histories, %d decisions with independent links", cases, checks)
}

// The same registered observations are compatible with two underlying worlds.
// When the upstream writer splits one source, the database cannot infer that.
func TestWrongRegistrationCanProduceFalseApproval(t *testing.T) {
	db := openStore(t)
	for _, id := range []string{"original", "forward"} {
		link(t, db, add(t, db, "alarm", id, false), add(t, db, "alarm", id, true), 1)
	}
	rows := []support.Report{{ID: "original", Origin: "sensor"}, {ID: "forward", Origin: "sensor"}}
	truth, err := support.Summarize(rows, 2)
	require.NoError(t, err)
	require.False(t, truth.Eligible)
	observed, err := Resolve(t.Context(), db, "alarm", 1, rows)
	require.NoError(t, err)
	got, err := support.Summarize(observed, 2)
	require.NoError(t, err)
	require.True(t, got.Eligible, "the mislabeled graph supplies two apparently independent sources")
	require.Equal(t, []string{"forward", "original"}, got.Supporting)
}
