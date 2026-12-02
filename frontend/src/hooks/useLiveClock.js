import { useEffect, useState } from 'react';

function formatIST(date) {
  const day = date.toLocaleString('en-IN', {
    day: '2-digit',
    timeZone: 'Asia/Kolkata',
  });
  const month = date.toLocaleString('en-IN', {
    month: 'short',
    timeZone: 'Asia/Kolkata',
  });
  const year = date.toLocaleString('en-IN', {
    year: 'numeric',
    timeZone: 'Asia/Kolkata',
  });
  const time = date.toLocaleTimeString('en-IN', {
    hour12: false,
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    timeZone: 'Asia/Kolkata',
  });
  return `${day} ${month} ${year} | ${time} IST`;
}

/**
 * Returns a formatted live IST telemetry clock string updated every second.
 */
export function useLiveClock() {
  const [clock, setClock] = useState(() => formatIST(new Date()));

  useEffect(() => {
    const timer = setInterval(() => {
      setClock(formatIST(new Date()));
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  return clock;
}
