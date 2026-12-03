# JavaScript and TypeScript dataset benchmarks

Measured on Windows 11 with Node 26.10.0, V8 14.6.202.34-node.34, and an AMD Ryzen 7 5825U.
Each process ran three warmup iterations and returned the median of seven timed kernel iterations.
The default-size timings are medians from five alternating launches per variant. Speedup is the bad median divided by the good median. Values below 1 mean the rewrite took longer.
The max-size column measures the full bad process, including warmup, setup, and cleanup.

Both variants returned identical checksums at every declared benchmark size.
Several corrected kernels run below the approximate 50 ms default-size target. The longest recorded bad run at the largest sizes was 7.12 s. The network servers schedule a 2 ms delay per reply, and observed timings also include Windows timer granularity, serialization, and loopback transport.

## JavaScript

| Case | Change measured | Default N | Bad median (ms) | Good median (ms) | Speedup | Bad wall at max N (s) | Myth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [GS101-catalog-concat](GS101-catalog-concat/case.toml) | Existing fragments joined once | 160,000 | 6.658 | 3.303 | 2.02× | 0.24 |  |
| [GS101-catalog-indexing](GS101-catalog-indexing/case.toml) | Joined catalog with character access | 160,000 | 6.901 | 3.644 | 1.89× | 0.30 |  |
| [GS101-catalog-length-preflight](GS101-catalog-length-preflight/case.toml) | Text length from generated rows | 95,000 | 12.333 | 18.019 | 0.68× | 0.69 | Yes |
| [GS102-session-spot-membership](GS102-session-spot-membership/case.toml) | Set membership | 6,500 | 28.624 | 0.549 | 52.17× | 0.91 |  |
| [GS103-sensor-label-regex](GS103-sensor-label-regex/case.toml) | Hoisted route regex | 550,000 | 160.087 | 17.107 | 9.36× | 2.69 |  |
| [GS105-room-exhibit-join](GS105-room-exhibit-join/case.toml) | Room lookup indexed by ID | 5,500 | 15.038 | 0.698 | 21.53× | 0.42 |  |
| [GS106-peak-gust](GS106-peak-gust/case.toml) | Single-pass maximum | 150,000 | 50.606 | 1.593 | 31.76× | 1.48 |  |
| [GS110-swell-number-format](GS110-swell-number-format/case.toml) | Shared Intl formatter | 4,500 | 281.993 | 4.939 | 57.10× | 4.47 |  |
| [GS113-calibration-copy](GS113-calibration-copy/case.toml) | Copy only the mutated sample | 36,000 | 46.147 | 1.546 | 29.84× | 1.22 |  |
| [GS113-calibration-snapshot](GS113-calibration-snapshot/case.toml) | Full structured clone | 36,000 | 55.900 | 129.157 | 0.43× | 1.22 | Yes |
| [GS114-session-duration-list](GS114-session-duration-list/case.toml) | Push into the accumulator | 8,500 | 118.774 | 0.366 | 324.08× | 2.85 |  |
| [GS115-gallery-breadth-first](GS115-gallery-breadth-first/case.toml) | Read cursor into a queue | 42,000 | 56.103 | 0.960 | 58.46× | 1.35 |  |
| [GS201-telemetry-file-stream](GS201-telemetry-file-stream/case.toml) | Stream the CSV line by line | 600,000 | 209.637 | 267.319 | 0.78× | 3.07 | Yes |
| [GS303-cockpit-file-handler](GS303-cockpit-file-handler/case.toml) | Load an immutable archive once | 40 | 274.831 | 216.835 | 1.27× | 5.28 |  |
| [GS304-telemetry-debug-format](GS304-telemetry-debug-format/case.toml) | Guard disabled debug formatting | 500,000 | 128.486 | 13.007 | 9.88× | 2.31 |  |
| [GS401-exhibit-batch](GS401-exhibit-batch/case.toml) | One museum attendance request | 24 | 368.698 | 15.277 | 24.13× | 6.09 |  |
| [GS402-swell-concurrency](GS402-swell-concurrency/case.toml) | Up to eight simultaneous forecasts | 28 | 431.116 | 61.133 | 7.05× | 6.44 |  |
| [GS403-alert-profile-ttl](GS403-alert-profile-ttl/case.toml) | Reuse the alert profile until expiry | 24 | 376.646 | 15.443 | 24.39× | 5.88 |  |
| [GS501-room-attendance](GS501-room-attendance/case.toml) | Attendance left join | 24,000 | 39.801 | 30.462 | 1.31× | 1.03 |  |
| [GS504-telemetry-transaction](GS504-telemetry-transaction/case.toml) | One durable batch transaction | 128 | 289.510 | 4.626 | 62.58× | 5.14 |  |
| [GS901-catalog-label-batch](GS901-catalog-label-batch/case.toml) | Batched labels cached by prompt | 24 | 401.590 | 15.554 | 25.82× | 7.12 |  |

## TypeScript

| Case | Change measured | Default N | Bad median (ms) | Good median (ms) | Speedup | Bad wall at max N (s) | Myth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| [GS102-reef-membership](../typescript/GS102-reef-membership/case.toml) | Set membership | 6,500 | 38.149 | 0.625 | 61.07× | 1.43 |  |
| [GS114-session-record](../typescript/GS114-session-record/case.toml) | Write into a typed record | 600 | 29.174 | 0.219 | 133.40× | 1.38 |  |
| [GS501-typed-room-attendance](../typescript/GS501-typed-room-attendance/case.toml) | Typed attendance left join | 24,000 | 49.410 | 39.119 | 1.26× | 1.82 |  |
| [GS604-gallery-layout-model](../typescript/GS604-gallery-layout-model/case.toml) | Batch writes before layout reads | 3,200 | 29.210 | 0.657 | 44.49× | 1.00 |  |

The cached GS303 handler had a lower median at the default size. At the largest size, the single cached run was slower while transferring the same snapshot bytes.

## Myth cases

- **GS101 generated rows.** V8 can retain a rope when the consumer reads only its length. Appending generated rows took less time than collecting and joining them. Joining already prepared fragments won in the other two GS101 fixtures, including the one with indexed reads.
- **GS113 independent snapshots.** The JSON round trip beat `structuredClone` on these plain telemetry records. The targeted copy was faster and preserves the semantics of the narrower operation, where only the sample is mutated.
- **GS201 CSV streaming.** `readline` avoids retaining the whole file and a split line array. The streamed version took longer. Its memory benefit follows from processing the input incrementally.
