export function mountLocateButton(button, showNearestSpot, showLocationError) {
  function locate() {
    navigator.geolocation.getCurrentPosition(
      position => showNearestSpot(position.coords),
      showLocationError,
      { enableHighAccuracy: false, maximumAge: 120_000, timeout: 5000 }
    );
  }
  button.addEventListener('click', locate);
  return () => button.removeEventListener('click', locate);
}
