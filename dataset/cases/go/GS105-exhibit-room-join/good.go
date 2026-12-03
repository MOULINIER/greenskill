package main

import (
	"fmt"
	"os"
	"slices"
	"strconv"
	"time"
)

type room struct {
	code     uint32
	capacity uint64
}

type exhibit struct {
	roomCode uint32
	visits   uint64
}

func occupancyDigest(exhibits []exhibit, rooms []room) uint64 {
	capacityByRoom := make(map[uint32]uint64, len(rooms))
	for _, room := range rooms {
		capacityByRoom[room.code] = room.capacity
	}

	var digest uint64
	for _, exhibit := range exhibits {
		digest += exhibit.visits * capacityByRoom[exhibit.roomCode]
	}
	return digest
}

func main() {
	n := 4800000
	if len(os.Args) > 1 {
		var err error
		n, err = strconv.Atoi(os.Args[1])
		if err != nil || n < 0 {
			fmt.Fprintln(os.Stderr, "expected a nonnegative workload size")
			os.Exit(2)
		}
	}
	rooms := make([]room, 144)
	for i := range rooms {
		rooms[i] = room{uint32(1000 + i), uint64(20 + i%75)}
	}
	exhibits := make([]exhibit, n)
	for i := range exhibits {
		exhibits[i] = exhibit{uint32(1000 + (i*37)%160), uint64(40 + i%700)}
	}

	var checksum uint64
	var timings [7]int64
	for iteration := range 3 + len(timings) {
		started := time.Now()
		checksum = occupancyDigest(exhibits, rooms)
		elapsed := time.Since(started).Nanoseconds()
		if iteration >= 3 {
			timings[iteration-3] = elapsed
		}
	}
	slices.Sort(timings[:])
	fmt.Printf("checksum=%x\nkernel_ns=%d\n", checksum, timings[len(timings)/2])
}
