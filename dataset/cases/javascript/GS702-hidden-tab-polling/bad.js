export function mountStatusPanel(renderStatus) {
  async function refresh() {
    const response = await fetch('/api/cockpit/status');
    if (response.ok) renderStatus(await response.json());
  }

  refresh();
  setInterval(refresh, 500);
}
