# GreenSkill C# and Java microbenchmarks

Measured on Windows 11 with an AMD Ryzen 7 5825U, .NET SDK 10.0.403 with runtime 10.0.14, and Temurin Java 21.0.12.1. C# was built in Release and Java was compiled with `javac` before timing. Each fresh process performed three warmups and seven timed kernel iterations. The tables show the median of five process medians per variant at `default_n`, alternating execution order. Speedup is baseline divided by revised kernel time. Parentheses show each variant's interquartile range across the five launches.

All checksums matched at all three declared sizes. The last column gives the baseline process wall time from one launch at the largest size, including fixture setup and warmups. Twenty-four revised kernels finish in under the contract's approximate 50 ms target. The fixtures keep the baselines within the ten-second budget.


## C#

| Case | Default N | Baseline ms (IQR) | Revised ms (IQR) | Speedup | Myth | Max N | Baseline wall at max N |
| --- | ---: | ---: | ---: | ---: | :---: | ---: | ---: |
| [GS101-rent-receipt-csv](GS101-rent-receipt-csv/case.toml) | 4,500 | 77.982 (53.650–85.501) | 0.372 (0.346–0.630) | 209.63× | — | 6,500 | 1.37 s |
| [GS102-licensed-surf-spots](GS102-licensed-surf-spots/case.toml) | 35,000 | 101.225 (100.349–101.578) | 0.265 (0.263–0.270) | 382.56× | — | 85,000 | 3.93 s |
| [GS103-exhibit-code-regex](GS103-exhibit-code-regex/case.toml) | 30,000 | 89.282 (83.987–112.063) | 4.802 (4.373–5.372) | 18.59× | — | 120,000 | 2.91 s |
| [GS106-coolest-sensor-reading](GS106-coolest-sensor-reading/case.toml) | 500,000 | 3.396 (3.339–3.500) | 1.968 (1.901–1.969) | 1.73× | — | 2,000,000 | 0.26 s |
| [GS107-calibrated-feed](GS107-calibrated-feed/case.toml) | 500,000 | 83.334 (83.329–85.026) | 44.342 (43.567–46.356) | 1.88× | — | 2,000,000 | 3.98 s |
| [GS107-telemetry-exists](GS107-telemetry-exists/case.toml) | 500,000 | 0.475 (0.474–0.570) | 0.000200 (0.000200–0.000200) | 2375.50× | — | 2,000,000 | 0.23 s |
| [GS108-sensor-voltage-parse](GS108-sensor-voltage-parse/case.toml) | 35,000 | 71.092 (69.903–72.545) | 0.551 (0.545–0.561) | 129.00× | — | 120,000 | 2.34 s |
| [GS109-boxed-session-durations](GS109-boxed-session-durations/case.toml) | 1,000,000 | 105.747 (90.313–106.319) | 2.769 (2.745–2.881) | 38.19× | — | 3,000,000 | 2.78 s |
| [GS110-receipt-json-options](GS110-receipt-json-options/case.toml) | 40,000 | 67.253 (66.845–79.875) | 19.203 (18.980–19.591) | 3.50× | — | 120,000 | 2.23 s |
| [GS202-receivable-list-capacity](GS202-receivable-list-capacity/case.toml) | 1,000,000 | 8.692 (8.634–8.793) | 3.689 (3.644–3.716) | 2.36× | — | 4,000,000 | 0.48 s |
| [GS203-materialized-surf-rollup](GS203-materialized-surf-rollup/case.toml) | 1,000,000 | 4.670 (4.066–5.081) | 2.920 (2.850–3.418) | 1.60× | — | 4,000,000 | 0.35 s |
| [GS302-telemetry-file-buffer](GS302-telemetry-file-buffer/case.toml) | 35,000 | 217.676 (171.519–254.033) | 14.653 (14.145–15.570) | 14.86× | — | 80,000 | 3.29 s |
| [GS401-batch-surf-spots](GS401-batch-surf-spots/case.toml) | 40 | 617.110 (616.439–617.246) | 30.976 (30.424–31.147) | 19.92× | — | 56 | 8.85 s |
| [GS404-reuse-http-client](GS404-reuse-http-client/case.toml) | 40 | 633.076 (632.897–656.354) | 616.314 (612.598–630.156) | 1.03× | Yes | 44 | 7.16 s |
| [GS501-lease-receipt-join](GS501-lease-receipt-join/case.toml) | 3,500 | 38.986 (38.301–39.512) | 7.140 (7.064–7.406) | 5.46× | — | 10,000 | 1.39 s |
| [GS504-batch-receipt-inserts](GS504-batch-receipt-inserts/case.toml) | 45 | 394.788 (378.214–405.134) | 20.260 (19.837–20.268) | 19.49× | — | 90 | 8.27 s |
| [GS511-filter-outstanding-receipts](GS511-filter-outstanding-receipts/case.toml) | 45,000 | 149.254 (129.672–150.069) | 24.601 (20.883–29.736) | 6.07× | — | 90,000 | 3.77 s |
| [GS511-lease-receipt-navigation](GS511-lease-receipt-navigation/case.toml) | 1,300 | 332.521 (282.715–334.234) | 56.700 (50.875–64.142) | 5.86× | — | 3,000 | 7.34 s |
| [GS511-readonly-receipt-tracking](GS511-readonly-receipt-tracking/case.toml) | 45,000 | 332.854 (300.121–337.283) | 99.490 (86.501–107.258) | 3.35× | — | 70,000 | 3.76 s |

## Java

| Case | Default N | Baseline ms (IQR) | Revised ms (IQR) | Speedup | Myth | Max N | Baseline wall at max N |
| --- | ---: | ---: | ---: | ---: | :---: | ---: | ---: |
| [GS101-session-csv](../java/GS101-session-csv/case.toml) | 3,500 | 16.059 (15.853–16.552) | 1.125 (1.110–1.901) | 14.28× | — | 8,000 | 1.50 s |
| [GS102-licensed-surf-spots](../java/GS102-licensed-surf-spots/case.toml) | 12,000 | 94.915 (89.559–106.599) | 1.517 (1.256–1.530) | 62.58× | — | 22,000 | 3.07 s |
| [GS103-exhibit-code-regex](../java/GS103-exhibit-code-regex/case.toml) | 120,000 | 41.136 (37.964–47.780) | 16.312 (15.004–18.133) | 2.52× | — | 300,000 | 1.51 s |
| [GS108-sensor-voltage-parse](../java/GS108-sensor-voltage-parse/case.toml) | 35,000 | 13.923 (13.439–14.430) | 0.607 (0.576–0.714) | 22.95× | — | 120,000 | 1.13 s |
| [GS109-boxed-receipt-total](../java/GS109-boxed-receipt-total/case.toml) | 1,500,000 | 9.781 (9.718–11.328) | 0.383 (0.376–0.442) | 25.57× | — | 4,000,000 | 0.37 s |
| [GS110-session-date-formatter](../java/GS110-session-date-formatter/case.toml) | 160,000 | 83.501 (73.051–86.460) | 25.935 (25.575–30.089) | 3.22× | — | 400,000 | 2.51 s |
| [GS115-telemetry-queue](../java/GS115-telemetry-queue/case.toml) | 27,000 | 49.032 (44.854–53.451) | 1.195 (1.175–1.272) | 41.02× | — | 64,000 | 2.73 s |
| [GS302-telemetry-file-buffer](../java/GS302-telemetry-file-buffer/case.toml) | 35,000 | 247.729 (179.624–334.192) | 5.322 (3.821–5.346) | 46.54× | — | 120,000 | 6.09 s |

## Interpretation

A case is marked `myth = true` when the default workload shows less than 10% median speedup on this host.

- **GS404-reuse-http-client (C#, 1.03×)**. The fixed loopback response delay dominates client lifetime overhead here. Connection reuse still avoids creating a pool and opening a TCP connection for every request.

The GS106 baseline uses a single LINQ scan on .NET 10. Any speedup reflects implementation overhead for this input and runtime. [LINQ source](https://github.com/dotnet/runtime/blob/v10.0.14/src/libraries/System.Linq/src/System/Linq/OrderedEnumerable.SpeedOpt.cs)

The GS107 existence check short-circuits on the first input in this fixture. Its revised time is close to the stopwatch resolution, so the ratio is approximate. The GS102 C# timings cover membership probes against an index built during fixture setup. The Java revision includes the cost of building the index.

The source-launch validator reported a timing reversal for GS203 at N=50,000. The five-launch Release benchmark measured a 1.60x speedup at the default workload of 1,000,000 rows. The consolidated validator checked 38 items with zero errors and one timing warning.

The SQL cases use Microsoft.Data.Sqlite 11.0.0. The EF cases pin Microsoft.EntityFrameworkCore.Sqlite 10.0.15 for the .NET 10 target. Both packages run as C# file-based apps. [SQLite package](https://www.nuget.org/packages/Microsoft.Data.Sqlite/11.0.0), [EF Core package](https://www.nuget.org/packages/Microsoft.EntityFrameworkCore.Sqlite/10.0.15)
