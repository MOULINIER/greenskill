import { useEffect, useState } from 'react';

export function RoomExhibits({ roomId }) {
  const [exhibits, setExhibits] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    const controller = new AbortController();
    setError(null);
    fetch('/api/rooms/' + encodeURIComponent(roomId) + '/exhibits', { signal: controller.signal })
      .then(response => {
        if (!response.ok) throw new Error('Could not load exhibits');
        return response.json();
      })
      .then(data => {
        if (!controller.signal.aborted) setExhibits(data);
      })
      .catch(error => {
        if (!controller.signal.aborted) setError(error.message);
      });

    return () => controller.abort();
  }, [roomId]);

  if (error) return <p role="alert">{error}</p>;
  return <ul>{exhibits.map(exhibit => <li key={exhibit.id}>{exhibit.title}</li>)}</ul>;
}
