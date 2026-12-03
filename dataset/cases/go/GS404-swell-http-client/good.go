package main

import (
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"slices"
	"strconv"
	"time"
)

func fetchForecast(client *http.Client, endpoint string) uint64 {
	response, err := client.Get(endpoint)
	if err != nil {
		panic(err)
	}
	defer response.Body.Close()
	if response.StatusCode != http.StatusOK {
		panic(response.Status)
	}
	var swell uint64
	if err := json.NewDecoder(response.Body).Decode(&swell); err != nil {
		panic(err)
	}
	if _, err := io.Copy(io.Discard, response.Body); err != nil {
		panic(err)
	}
	return swell
}

func forecastDigest(endpoint string, requests int) uint64 {
	client := &http.Client{Transport: &http.Transport{}, Timeout: time.Second}
	defer client.CloseIdleConnections()

	var digest uint64
	for i := range requests {
		digest += fetchForecast(client, endpoint+"?spot="+strconv.Itoa(i%12))
	}
	return digest
}

func main() {
	n := 24
	if len(os.Args) > 1 {
		var err error
		n, err = strconv.Atoi(os.Args[1])
		if err != nil || n < 0 {
			fmt.Fprintln(os.Stderr, "expected a nonnegative workload size")
			os.Exit(2)
		}
	}
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		time.Sleep(2 * time.Millisecond)
		spot, err := strconv.Atoi(r.URL.Query().Get("spot"))
		if err != nil {
			http.Error(w, "unknown spot", http.StatusBadRequest)
			return
		}
		w.Header().Set("Content-Type", "application/json")
		fmt.Fprintln(w, 84+spot*3)
	}))
	defer server.Close()

	var checksum uint64
	var timings [7]int64
	for iteration := range 3 + len(timings) {
		started := time.Now()
		checksum = forecastDigest(server.URL, n)
		elapsed := time.Since(started).Nanoseconds()
		if iteration >= 3 {
			timings[iteration-3] = elapsed
		}
	}
	slices.Sort(timings[:])
	fmt.Printf("checksum=%x\nkernel_ns=%d\n", checksum, timings[len(timings)/2])
}
