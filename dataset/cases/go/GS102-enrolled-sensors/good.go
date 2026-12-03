package main

import (
	"fmt"
	"os"
	"slices"
	"strconv"
	"time"
)

type reading struct {
	sensor string
	milliC uint64
}

func enrolledTemperatures(sensorReadings []reading, enrolled []string) uint64 {
	registry := make(map[string]struct{}, len(enrolled))
	for _, sensor := range enrolled {
		registry[sensor] = struct{}{}
	}
	var digest uint64
	for _, reading := range sensorReadings {
		if _, ok := registry[reading.sensor]; ok {
			digest += reading.milliC
		}
	}
	return digest
}

func main() {
	n := 4500000
	if len(os.Args) > 1 {
		var err error
		n, err = strconv.Atoi(os.Args[1])
		if err != nil || n < 0 {
			fmt.Fprintln(os.Stderr, "expected a nonnegative workload size")
			os.Exit(2)
		}
	}
	sensors := make([]string, 32)
	for i := range sensors {
		sensors[i] = fmt.Sprintf("probe-%04d", i)
	}
	sensorReadings := make([]reading, n)
	for i := range sensorReadings {
		sensorReadings[i] = reading{sensors[(i*13)%len(sensors)], uint64(18000 + i%26000)}
	}
	enrolled := sensors[:8]

	var checksum uint64
	var timings [7]int64
	for iteration := range 3 + len(timings) {
		started := time.Now()
		checksum = enrolledTemperatures(sensorReadings, enrolled)
		elapsed := time.Since(started).Nanoseconds()
		if iteration >= 3 {
			timings[iteration-3] = elapsed
		}
	}
	slices.Sort(timings[:])
	fmt.Printf("checksum=%x\nkernel_ns=%d\n", checksum, timings[len(timings)/2])
}
