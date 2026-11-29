import { useEffect, useState } from 'react';

export type DeviceStatus = 'online' | 'offline' | 'checking' | 'unknown';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8080/api')
  .replace(/\/+$/, '');
const POLL_DELAY_MS = 12_000;
const REQUEST_TIMEOUT_MS = 7_000;

export function useDeviceStatus() {
  const [status, setStatus] = useState<DeviceStatus>('checking');
  const [hasError, setHasError] = useState(false);

  useEffect(() => {
    let disposed = false;
    let requestInFlight = false;
    let requestController: AbortController | undefined;

    async function checkStatus() {
      if (requestInFlight || disposed) return;
      requestInFlight = true;
      setStatus('checking');
      setHasError(false);
      requestController = new AbortController();
      const requestTimeout = setTimeout(
        () => requestController?.abort(),
        REQUEST_TIMEOUT_MS,
      );

      try {
        const response = await fetch(`${API_BASE}/device/status`, {
          signal: requestController.signal,
        });
        const result: { status?: string } = await response.json();

        if (!response.ok || (result.status !== 'online' && result.status !== 'offline')) {
          if (!disposed) {
            setStatus('unknown');
            setHasError(true);
          }
        } else if (!disposed) {
          setStatus(result.status);
        }
      } catch {
        if (!disposed) {
          setStatus('unknown');
          setHasError(true);
        }
      } finally {
        clearTimeout(requestTimeout);
        requestInFlight = false;
      }
    }

    void checkStatus();
    const pollInterval = setInterval(() => void checkStatus(), POLL_DELAY_MS);
    return () => {
      disposed = true;
      clearInterval(pollInterval);
      requestController?.abort();
    };
  }, []);

  return { status, hasError };
}
