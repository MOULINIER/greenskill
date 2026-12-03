const bulletinStates = ['open', 'advisory', 'closed'];

export function coastalBulletins(spots) {
  return spots.filter(spot => bulletinStates.includes(spot.state));
}
