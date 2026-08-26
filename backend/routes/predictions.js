// src/routes/predictions.js

const express = require('express');
const router = express.Router();
const { getPredictions, getLatestPrediction, createPrediction } = require('../controllers/predictionsController');

// GET  /api/predictions         → fetch last 12 predictions (for spoilage history chart)
// GET  /api/predictions/latest  → fetch only the newest prediction (for homepage banner)
// POST /api/predictions         → AI model posts a new prediction here

router.get('/',        getPredictions);
router.get('/latest',  getLatestPrediction);
router.post('/',       createPrediction);

module.exports = router;
