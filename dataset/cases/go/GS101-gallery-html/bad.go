package main

import (
	"fmt"
	"html"
	"os"
	"slices"
	"strconv"
	"time"
)

func renderGallery(exhibitTitles []string) string {
	markup := "<ul>"
	for _, title := range exhibitTitles {
		markup += "<li>" + html.EscapeString(title) + "</li>"
	}
	return markup + "</ul>"
}

func galleryDigest(exhibitTitles []string, galleries int) uint64 {
	var digest uint64
	for gallery := range galleries {
		width := 8 + gallery%7
		offset := gallery % (len(exhibitTitles) - width + 1)
		markup := renderGallery(exhibitTitles[offset : offset+width])
		var page uint64 = 14695981039346656037
		for i := range len(markup) {
			page = (page ^ uint64(markup[i])) * 1099511628211
		}
		digest += page
	}
	return digest
}

func main() {
	n := 45000
	if len(os.Args) > 1 {
		var err error
		n, err = strconv.Atoi(os.Args[1])
		if err != nil || n < 0 {
			fmt.Fprintln(os.Stderr, "expected a nonnegative workload size")
			os.Exit(2)
		}
	}
	exhibitTitles := make([]string, 120)
	for i := range exhibitTitles {
		exhibitTitles[i] = fmt.Sprintf("Archive object \"%03d\"", i)
	}

	var checksum uint64
	var timings [7]int64
	for iteration := range 3 + len(timings) {
		started := time.Now()
		checksum = galleryDigest(exhibitTitles, n)
		elapsed := time.Since(started).Nanoseconds()
		if iteration >= 3 {
			timings[iteration-3] = elapsed
		}
	}
	slices.Sort(timings[:])
	fmt.Printf("checksum=%x\nkernel_ns=%d\n", checksum, timings[len(timings)/2])
}
