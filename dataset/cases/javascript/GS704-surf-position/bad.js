export function mountLocateButton(button, showNearestSpot, showLocationError) {
  navigator.geolocation.watchPosition(
    position => showNearestSpot(position.coords),
    showLocationError,
    { enableHighAccuracy: true, maximumAge: 0 }
  );
}
