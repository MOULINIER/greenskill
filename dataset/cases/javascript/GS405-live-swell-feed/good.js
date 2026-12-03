export function subscribeToSwell(renderForecast) {
  const feed = new EventSource('/api/swell/events');
  feed.addEventListener('forecast', event => renderForecast(JSON.parse(event.data)));
  return () => feed.close();
}
