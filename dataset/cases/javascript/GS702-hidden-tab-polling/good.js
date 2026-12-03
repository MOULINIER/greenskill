export function mountStatusPanel(renderStatus) {
  let timer;
  let activeRequest;

  async function refresh() {
    if (activeRequest) return;
    const controller = new AbortController();
    activeRequest = controller;
    try {
      const response = await fetch('/api/cockpit/status', { signal: controller.signal });
      if (response.ok) {
        const status = await response.json();
        if (!controller.signal.aborted) renderStatus(status);
      }
    } catch (error) {
      if (!controller.signal.aborted) renderStatus(null, error);
    } finally {
      if (activeRequest === controller) activeRequest = undefined;
    }
  }

  function stop() {
    clearInterval(timer);
    activeRequest?.abort();
    activeRequest = undefined;
  }

  function syncVisibility() {
    stop();
    if (document.hidden) return;
    refresh();
    timer = setInterval(refresh, 30_000);
  }

  document.addEventListener('visibilitychange', syncVisibility);
  syncVisibility();
  return () => {
    stop();
    document.removeEventListener('visibilitychange', syncVisibility);
  };
}
