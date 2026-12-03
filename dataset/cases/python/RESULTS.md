# Python benchmark results

Measured on Windows-11-10.0.26300-SP0 with CPython 3.14.5.
Each process ran three warmups and reported the median kernel time of seven measured iterations.
For GS103, GS201, GS203, GS404 and GS701, the default-size figures are medians of three fresh process results per variant, with the run order alternated.
Speedup is baseline divided by revised kernel time. A value below 1 means the revision took longer.
The myth flag describes default-size elapsed time on this runtime and fixture. Memory use and CPU time while waiting can improve independently.

Checksums matched at all three declared sizes of every case.
The longest baseline process at its largest declared size took 7.24 s (GS110-decimal-context, N=350,000).
Small batch and lookup fixtures stay below 50 ms when the corrected kernel removes most of the work. The baseline runtime cap and fixed loopback latency constrain further scaling.

## GS101 Serialize surf sessions

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 65,000 | 47,817,200 | 22,014,000 | 2.17× | No |

## GS102 Select telemetry from registered sensors

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 360,000 | 154,805,300 | 22,779,600 | 6.80× | No |

## GS103 Parse exhibit accession labels

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 105,000 | 232,332,600 | 118,164,200 | 1.97× | No |

The 12 expressions fit in CPython 3.14’s regex cache. This comparison measures repeated pattern construction and the cache lookup against reuse of a compiled Pattern.

## GS105 Attach room names to exhibits

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 250,000 | 221,369,300 | 34,821,900 | 6.36× | No |

## GS106 Find the coldest observation

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 640,000 | 394,931,100 | 100,161,000 | 3.94× | No |

## GS110 Round museum donations

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 200,000 | 415,090,700 | 141,653,600 | 2.93× | No |

The context is local to the job. Quantize uses exact fixture values or rounds with one policy, and no caller reads the context flags.

## GS111 Count routes across a dune grid

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 240 | 81,936,900 | 58,200 | 1407.85× | No |

The cached variant clears the map at each benchmark iteration.

## GS113 Prepare surf reports for publication

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 14,000 | 109,170,300 | 2,312,100 | 47.22× | No |

Spot data and measurements are immutable tuples with immutable members.

## GS114 Collect accession numbers

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 8,500 | 56,181,500 | 495,400 | 113.41× | No |

## GS115 Dispatch cockpit readings

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 23,000 | 42,498,900 | 3,132,400 | 13.57× | No |

## GS201 Count telemetry archive records

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 1,100,000 | 169,901,700 | 289,523,400 | 0.59× | Yes |

Buffered line iteration bounds peak memory, but it does not improve wall time on this fixture. CPython's bulk read and splitlines can count this archive faster while allocating space for the whole file and its lines.

## GS203 Aggregate water-quality measurements

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 700,000 | 181,552,300 | 143,032,200 | 1.27× | No |

The generator avoids creating an intermediate list. It improved elapsed time at the default size, while the list comprehension won at the smallest measured size.

## GS301 Calibrate desert temperature readings

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 1,100 | 580,996,200 | 641,400 | 905.83× | No |

## GS304 Summarize cockpit telemetry

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 320,000 | 268,423,400 | 89,444,300 | 3.00× | No |

## GS401 Load water-quality reports

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 24 | 76,219,000 | 4,656,800 | 16.37× | No |

Both variants use the same persistent HTTP transport. The local service models 2 ms of latency per request, so one batch finishes well below 50 ms.

## GS404 Reuse a cockpit connection across stations

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 24 | 119,121,900 | 75,724,600 | 1.57× | No |

The fixture uses HTTP/1.1 on loopback. It measures TCP and server connection overhead alongside fixed response latency, with no TLS handshakes.

## GS501 Summarize sessions by surf spot

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 14,500 | 63,729,800 | 43,238,700 | 1.47× | No |

A local SQLite connection has no per-query network latency. The fixture includes spots with zero sessions to verify the outer join.

## GS503 Summarize validated session history

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 480,000 | 302,971,700 | 53,453,500 | 5.67× | No |

## GS504 Store a cockpit telemetry upload

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 48 | 162,652,400 | 1,732,300 | 93.89× | No |

Both variants use WAL with synchronous FULL. The fixture clears previous rows outside timing. Batch rollback on a write failure is deliberate; the fixture contains only validated inputs.

## GS507 Resolve hourly station calibrations

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 380 | 177,938,500 | 28,361,100 | 6.27× | No |

The correction changes connection lifetime only and retains one lookup per station reference.

## GS701 Wait for a cockpit instrument snapshot

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 50 | 62,047,400 | 50,720,300 | 1.22× | No |

N is the instrument acquisition window in milliseconds. Wall time is dominated by that wait; spinning also occupies a CPU while waiting.

## GS901 Draft short captions for museum kiosks

| Default N | Baseline kernel_ns | Revised kernel_ns | Speedup | Myth |
| ---: | ---: | ---: | ---: | :---: |
| 24 | 74,671,400 | 4,150,600 | 17.99× | No |

A local deterministic completion stub models HTTP round trips only. The prompt cache lives for one kiosk export.
