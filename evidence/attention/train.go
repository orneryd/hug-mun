package attention

import (
	"errors"
	"math"
	"slices"
)

type triple [3]float64
type sample [9]triple

func examples(frames [][]float64, draws [][]int) ([]sample, int, error) {
	var bank [][]float64
	var masks [][3]bool
	for _, x := range frames {
		var m [3]bool
		for j, v := range x {
			if math.IsNaN(v) || math.Abs(v) > 1.000001 {
				return nil, 0, errors.New("invalid vector")
			}
			if v != 0 {
				m[j/(len(x)/3)] = true
			}
		}
		if slices.Contains(m[:], true) {
			bank = append(bank, x)
			masks = append(masks, m)
		}
	}
	var samples []sample
	for i, q := range bank {
		count := 0
		for _, yes := range masks[i] {
			if yes {
				count++
			}
		}
		if count < 2 {
			continue
		}
		if len(draws) <= len(samples) {
			return nil, 0, errors.New("missing draw")
		}
		draw := draws[len(samples)]
		if len(draw) != 9 || draw[0] < 0 || draw[0] >= 3 || !masks[i][draw[0]] {
			return nil, 0, errors.New("bad mask")
		}
		var z sample
		for j, k := range draw {
			if j == 0 {
				k = i
			} else if k == i || k < 0 || k >= len(bank) || slices.Contains(draw[1:j], k) {
				return nil, 0, errors.New("bad negative")
			}
			for a, v := range bank[k] {
				f := a / (len(q) / 3)
				if f != draw[0] {
					z[j][f] += q[a] * v
				}
			}
			for _, v := range z[j] {
				if math.Abs(v) > 1.000001 {
					return nil, 0, errors.New("expected unit vectors")
				}
			}
		}
		samples = append(samples, z)
	}
	if len(samples) != len(draws) || len(samples) == 0 {
		return nil, 0, errors.New("sample count mismatch")
	}
	return samples, len(bank), nil
}

// Listwise cross-entropy. Only the three biases, three slopes and mixing
// coefficient are adapted. Item zero is the original before masking.
func fit(samples []sample, initial []float64) []float64 {
	p := slices.Clone(initial)
	for range 100 {
		var g [7]float64
		for _, s := range samples {
			var a [9]triple
			var z, score [9]float64
			for j, x := range s {
				sum := 0.0
				for k, v := range x {
					a[j][k] = math.Exp(p[12+k] + p[15+k]*v)
					sum += a[j][k]
					score[j] += v * p[6+k]
				}
				for k, v := range x {
					a[j][k] /= sum
					z[j] += a[j][k] * v
				}
				score[j] += p[18] * z[j]
			}
			top := slices.Max(score[:])
			total := 0.0
			for j, v := range score {
				score[j] = math.Exp(v - top)
				total += score[j]
			}
			for j, x := range s {
				b := score[j] / total
				if j == 0 {
					b--
				}
				for k, v := range x {
					h := b * p[18] * a[j][k] * (v - z[j])
					g[k] += h
					g[3+k] += h * v
				}
				g[6] += b * z[j]
			}
		}
		for k, v := range g {
			p[12+k] -= 0.4 * (v/float64(len(samples)) + 0.003*p[12+k])
		}
	}
	for k, v := range p {
		p[k] = math.RoundToEven(v*1e10) / 1e10
	}
	return p
}
