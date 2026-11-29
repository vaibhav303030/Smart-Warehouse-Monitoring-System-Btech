const express = require('express');
const { getHardwareConnectionStatus } = require('../services/blynkDeviceStatus');

const router = express.Router();

router.get('/status', async (req, res) => {
  try {
    const isConnected = await getHardwareConnectionStatus();
    res.json({ status: isConnected ? 'online' : 'offline' });
  } catch (error) {
    console.error('[Blynk] Could not verify hardware status:', error.message);
    res.status(503).json({
      status: 'unknown',
      error: 'Device connectivity could not be verified',
    });
  }
});

module.exports = router;
