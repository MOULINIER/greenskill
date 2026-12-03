export async function fillForecast(getTide, getSwell, getWind) {
  const [tide, swell, wind] = await Promise.all([getTide(), getSwell(), getWind()]);
  return { tide, swell, wind };
}
