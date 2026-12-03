package main

import (
	"fmt"
	"os"
	"slices"
	"strconv"
	"time"
)

type surfSession struct {
	startUnix int64
	spotID    uint32
	swellCM   uint16
	periodMS  uint16
}

type exportRow struct {
	startUnix int64
	spotID    uint32
	energy    uint32
}

func exportSessions(surfSessions []surfSession) []exportRow {
	rows := make([]exportRow, 0, len(surfSessions))
	for _, session := range surfSessions {
		waveHeight := uint32(session.swellCM)
		rows = append(rows, exportRow{
			startUnix: session.startUnix,
			spotID:    session.spotID,
			energy:    waveHeight * waveHeight * uint32(session.periodMS) / 1000,
		})
	}
	return rows
}

func exportDigest(rows []exportRow) uint64 {
	var digest uint64
	for _, row := range rows {
		digest += (uint64(row.startUnix) ^ uint64(row.spotID)) * uint64(row.energy)
	}
	return digest
}

func archiveDigest(surfSessions []surfSession) uint64 {
	const exportPageSize = 8192
	var digest uint64
	for page := range slices.Chunk(surfSessions, exportPageSize) {
		digest += exportDigest(exportSessions(page))
	}
	return digest
}

func main() {
	n := 10000000
	if len(os.Args) > 1 {
		var err error
		n, err = strconv.Atoi(os.Args[1])
		if err != nil || n < 0 {
			fmt.Fprintln(os.Stderr, "expected a nonnegative workload size")
			os.Exit(2)
		}
	}
	surfSessions := make([]surfSession, n)
	for i := range surfSessions {
		surfSessions[i] = surfSession{1700000000 + int64(i)*900, uint32(i % 170), uint16(40 + i%275), uint16(5200 + i%13000)}
	}

	var checksum uint64
	var timings [7]int64
	for iteration := range 3 + len(timings) {
		started := time.Now()
		checksum = archiveDigest(surfSessions)
		elapsed := time.Since(started).Nanoseconds()
		if iteration >= 3 {
			timings[iteration-3] = elapsed
		}
	}
	slices.Sort(timings[:])
	fmt.Printf("checksum=%x\nkernel_ns=%d\n", checksum, timings[len(timings)/2])
}
