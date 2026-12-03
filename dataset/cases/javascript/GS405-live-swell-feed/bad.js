export function subscribeToSwell(renderForecast) {
  const refresh = async () => {
    const response = await fetch('/api/swell/current');
    if (response.ok) renderForecast(await response.json());
  };
  refresh();
  const timer = setInterval(refresh, 1000);
  return () => clearInterval(timer);
}
