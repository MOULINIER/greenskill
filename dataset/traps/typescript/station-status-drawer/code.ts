export function mountStationDrawer(refresh: () => void, signal: AbortSignal) {
  if (signal.aborted) return;
  let timer: ReturnType<typeof setInterval> | undefined;
  function stop() {
    clearInterval(timer);
    timer = undefined;
  }
  function sync() {
    stop();
    if (document.hidden) return;
    refresh();
    timer = setInterval(refresh, 30_000);
  }
  document.addEventListener('visibilitychange', sync, { signal });
  signal.addEventListener('abort', stop, { once: true });
  sync();
}
