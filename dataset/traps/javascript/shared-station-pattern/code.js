const stationPattern = /^NAM-[0-9]{3}$/;

export function stationSamples(readings) {
  return readings.filter(reading => stationPattern.test(reading.station));
}
