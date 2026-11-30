const express = require('express');
const router = express.Router();

router.get('/', async (req, res) => {
  const marketApiUrl = process.env.DATA_GOV_IN_API_KEY;
  if (!marketApiUrl) {
    return res.status(503).json({
      success: false,
      message: 'Market data is not configured. Set DATA_GOV_IN_API_KEY in the backend environment.',
    });
  }

  try {
    const response = await fetch(marketApiUrl);
    if (!response.ok) {
      return res.status(502).json({ success: false, message: 'The market data provider could not be reached.' });
    }

    const data = await response.json();
    const sourceRecords = Array.isArray(data) ? data : data.data || data.records || [];
    const records = sourceRecords.map((record) => ({
      ...record,
      arrival_date: record.arrival_date || record.date || '',
    }));
    return res.json({ success: true, records, total: data.meta?.total || data.total || records.length });
  } catch (error) {
    console.error('Market price request failed:', error.message);
    return res.status(502).json({ success: false, message: 'Could not load market prices right now.' });
  }
});

module.exports = router;