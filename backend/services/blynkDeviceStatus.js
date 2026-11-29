const BLYNK_STATUS_URL = 'https://blynk.cloud/external/api/isHardwareConnected';
const REQUEST_TIMEOUT_MS = 5000;

async function getHardwareStatus() {
  const token = process.env.BLYNK_TOKEN?.trim();
  if (!token) {
    throw new Error('BLYNK_TOKEN is not configured.');
  }

  const url = new URL(BLYNK_STATUS_URL);
  url.searchParams.set('token', token);

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    const response = await fetch(url, { signal: controller.signal });
    const result = (await response.text()).trim().toLowerCase();

    if (response.status === 401 || response.status === 403) {
      throw new Error('Blynk rejected the Auth Token.');
    }
    if (!response.ok) {
      throw new Error(`Blynk Cloud returned HTTP ${response.status}.`);
    }
    if (result === 'true') return 'online';
    if (result === 'false') return 'offline';

    throw new Error('Blynk Cloud returned an invalid connectivity response.');
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') {
      throw new Error('Blynk Cloud status request timed out.');
    }
    if (error instanceof Error && error.message.startsWith('Blynk ')) {
      throw error;
    }
    throw new Error('Unable to reach Blynk Cloud.');
  } finally {
    clearTimeout(timeout);
  }
}

module.exports = { getHardwareStatus };
