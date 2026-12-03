package telemetry

import "regexp"

var probeCode = regexp.MustCompile("^NAM-[0-9]{3}$")

func acceptedProbes(codes []string) int {
	count := 0
	for _, code := range codes {
		if probeCode.MatchString(code) {
			count++
		}
	}
	return count
}
