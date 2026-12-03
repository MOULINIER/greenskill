package main

import (
	"fmt"
	"os"
	"regexp"
	"slices"
	"strconv"
	"strings"
	"time"
)

var framePattern = regexp.MustCompile("^[0-9A-F]+$")

func acceptedPayloadBytes(frames []string) uint64 {
	var digest uint64
	for _, frame := range frames {
		if framePattern.MatchString(frame) {
			digest += uint64(len(frame))
		}
	}
	return digest
}

func main() {
	n := 12000
	if len(os.Args) > 1 {
		var err error
		n, err = strconv.Atoi(os.Args[1])
		if err != nil || n < 0 {
			fmt.Fprintln(os.Stderr, "expected a nonnegative workload size")
			os.Exit(2)
		}
	}
	payload := strings.Repeat("12AB34CD", 32)
	frames := make([]string, n)
	for i := range frames {
		frame := fmt.Sprintf("%s%04X", payload, i%10000)
		if i%13 == 0 {
			frame = "?" + frame[1:]
		}
		frames[i] = frame
	}

	var checksum uint64
	var timings [7]int64
	for iteration := range 3 + len(timings) {
		started := time.Now()
		checksum = acceptedPayloadBytes(frames)
		elapsed := time.Since(started).Nanoseconds()
		if iteration >= 3 {
			timings[iteration-3] = elapsed
		}
	}
	slices.Sort(timings[:])
	fmt.Printf("checksum=%x\nkernel_ns=%d\n", checksum, timings[len(timings)/2])
}
