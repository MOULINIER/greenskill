const dateFormat = new Intl.DateTimeFormat('en-GB', {
  timeZone: 'UTC',
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
});

export function scheduleLabel(surfSessions, date) {
  const title = dateFormat.format(new Date(date));
  const spots = [...new Set(surfSessions.map(session => session.spot))];
  return { title, spots };
}
