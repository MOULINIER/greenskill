import { useEffect, useState } from 'react';

export function useMuseumMetadata() {
  const [metadata, setMetadata] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/museum/metadata', { signal: controller.signal })
      .then(response => response.ok ? response.json() : null)
      .then(data => {
        if (!controller.signal.aborted) setMetadata(data);
      })
      .catch(error => {
        if (!controller.signal.aborted) console.warn(error.message);
      });
    return () => controller.abort();
  }, []);

  return metadata;
}
