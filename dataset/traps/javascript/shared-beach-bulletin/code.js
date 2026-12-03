export async function populateBeachPanel(spots, renderSpot) {
  const response = await fetch('/api/coast/bulletin');
  if (!response.ok) throw new Error('Coastal bulletin unavailable');
  const bulletin = await response.json();
  for (const spot of spots) renderSpot(spot, bulletin);
}
