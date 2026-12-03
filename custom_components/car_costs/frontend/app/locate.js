/* The phone's own position, only after the browser asked the user (needs https). */
export function myPosition(timeout = 8000) {
  return new Promise((resolve) => {
    if (!navigator.geolocation || !window.isSecureContext) return resolve(null);
    const done = setTimeout(() => resolve(null), timeout + 1000);   // an unanswered question
    navigator.geolocation.getCurrentPosition(
      (p) => { clearTimeout(done); resolve({ latitude: Number(p.coords.latitude.toFixed(5)), longitude: Number(p.coords.longitude.toFixed(5)) }); },
      () => { clearTimeout(done); resolve(null); },
      { enableHighAccuracy: true, timeout, maximumAge: 60000 },
    );
  });
}
