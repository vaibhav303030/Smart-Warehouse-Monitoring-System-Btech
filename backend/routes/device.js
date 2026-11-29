const express = require('express');
const router = express.Router();
const { getHardwareStatus } = require('../services/blynkDeviceStatus');

router.get('/status', async (req, res) => {
  try {
    const status = await getHardwareStatus();
    res.json({ success: true, status });
  } catch (error) {
    console.error('[Device status] Connectivity check failed:', error.message);
    res.status(503).json({
      success: false,
      status: 'unknown',
      message: 'Unable to verify device connectivity.',
    });
  }
});

module.exports = router;
