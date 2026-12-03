# Go microbenchmark results

Measured on December 3, 2026 with Go 1.27.0 on Windows 11 amd64 (build 26300), using an AMD Ryzen 7 5825U.

Each variant was built separately with `go build`. Each size used five alternating runs of the two executables. Each process warmed up the kernel three times and reported the median of seven timed iterations. The table reports the median and interquartile range (IQR) across the five process medians. Speedup is the original median divided by the revised median. The maximum runtime column covers the entire original process, including input setup and warmups. Builds were outside all measurements.

All 180 runs returned matching checksums within each case and workload size. The maximum process runtime for every original variant stayed below 10 seconds.

## Measurements

Bold workload sizes are defaults.

| Case | N | Original median (ms) | Original IQR (ms) | Revised median (ms) | Revised IQR (ms) | Speedup | Max original runtime (s) | Checksum (hex) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| GS101 Gallery HTML assembly | 15,000 | 48.99 | 1.80 | 25.93 | 0.92 | 1.89× | 0.81 | `5ed1afef90666a90` |
|  | **45,000** | 219.39 | 72.78 | 127.82 | 81.47 | 1.72× | 2.69 | `683a89f623d9330d` |
|  | 55,000 | 174.38 | 4.76 | 117.05 | 4.01 | 1.49× | 2.60 | `eb1fea79e6e24d75` |
| GS102 Telemetry sensor membership | 300,000 | 13.17 | 3.64 | 5.10 | 0.51 | 2.58× | 0.56 | `8953c4f4` |
|  | **4,500,000** | 225.99 | 56.91 | 97.41 | 18.27 | 2.32× | 3.00 | `81e5250dc` |
|  | 5,500,000 | 377.16 | 111.95 | 159.25 | 48.81 | 2.37× | 4.74 | `9eb5b0ce4` |
| GS103 Telemetry frame recognition | 3,000 | 39.36 | 12.51 | 22.34 | 7.68 | 1.76× | 0.95 | `afc44` |
|  | **12,000** | 150.05 | 63.13 | 106.77 | 28.46 | 1.41× | 2.57 | `2bf110` |
|  | 16,000 | 477.92 | 118.52 | 222.38 | 30.41 | 2.15× | 6.06 | `3a97c4` |
| GS105 Exhibit-to-room join | 500,000 | 36.92 | 6.81 | 11.10 | 1.23 | 3.33× | 0.93 | `2444a7bc1` |
|  | **4,800,000** | 317.76 | 36.06 | 92.58 | 26.89 | 3.43× | 3.86 | `15c42384c4` |
|  | 5,400,000 | 218.78 | 14.74 | 65.11 | 5.55 | 3.36× | 2.98 | `187c9bfb1a` |
| GS202 Surf session export capacity | 500,000 | 19.63 | 8.60 | 9.10 | 4.82 | 2.16× | 0.87 | `e46e79055c6439c0` |
|  | **10,000,000** | 207.75 | 46.40 | 91.98 | 9.36 | 2.26× | 3.16 | `b69978df7db552c2` |
|  | 11,000,000 | 374.86 | 146.21 | 133.22 | 19.06 | 2.81× | 5.42 | `f22464df99c5fb11` |
| GS404 Swell forecast HTTP client lifetime | 8 | 28.84 | 0.52 | 21.68 | 0.09 | 1.33× | 0.48 | `2f4` |
|  | **24** | 91.68 | 4.33 | 64.62 | 0.99 | 1.42× | 1.01 | `96c` |
|  | 48 | 186.46 | 3.87 | 126.05 | 0.32 | 1.48× | 2.02 | `12d8` |

GS202 reserves capacity per export page. GS404 keeps the request count and the simulated 2 ms latency constant, while the transport reuses loopback connections within each forecast batch.
