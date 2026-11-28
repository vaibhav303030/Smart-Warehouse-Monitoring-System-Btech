# OnionWatch Source Code Submission

This document contains the relevant application source files for submission. It is a separate documentation artifact only and does not alter or modify the original project files in any way.

## Included source scope
The following project source files are included in this document:

- backend/index.js
- backend/routes/readings.js
- backend/controllers/predictionsController.js
- backend/controllers/authMiddleware.js
- backend/services/blynkPoller.js
- frontend-only/src/App.tsx
- frontend-only/src/pages/HomePage.tsx
- frontend-only/src/pages/SpoilagePage.tsx
- aimodel/service/app.py

## Excluded from this submission
The following were intentionally excluded as they are non-source, dependency, generated, or binary artifacts:

- package-lock.json
- node_modules/
- playwright-report/
- test-results/
- output/
- dataset files and model binaries (*.keras, *.json model artifacts)
- images and screenshots
- generated reports and logs

---

## 1) backend/index.js

```js
// index.js
// C:\Users\DELL\Downloads\onionwatch-frontend-only\backend\index.js
// ─────────────────────────────────────────────────────────────────────────────

const express = require('express');
const cors    = require('cors');
const cookieParser = require('cookie-parser');
const path = require('path');
require('dotenv').config({ path: path.join(__dirname, '.env') });
const { connectRedis } = require('./redis');

// ── Import route files ────────────────────────────────────────────────────────
const readingsRoutes    = require('./routes/readings');
const predictionsRoutes = require('./routes/predictions');
const authRoutes = require('./routes/authRoutes');  
const profileRoutes = require('./routes/profile');
         // NEW

// ── Import Blynk poller ───────────────────────────────────────────────────────
const { startBlynkPoller } = require('./services/blynkPoller'); // NEW

const app  = express();
const PORT = process.env.PORT || 8080;

// ── Middleware ────────────────────────────────────────────────────────────────
app.use(cors({
  origin: 'http://localhost:5173',
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE'],
  allowedHeaders: ['Content-Type', 'Authorization'],
}));
app.use(express.json());
app.use('/uploads', express.static(path.join(__dirname, 'uploads')));
app.use('/api/uploads', express.static(path.join(__dirname, 'uploads')));


// ── Routes ────────────────────────────────────────────────────────────────────
app.use(cookieParser());
app.get('/api/health', (req, res) => {
  res.json({ success: true, message: 'OnionWatch API is running ✅', timestamp: new Date() });
});

app.use('/api/readings',    readingsRoutes);
app.use('/api/predictions', predictionsRoutes);

app.use('/api/auth', authRoutes);     // <-- NEW
app.use('/api/profile', profileRoutes);
                    // NEW

// ── 404 handler ───────────────────────────────────────────────────────────────
app.use((req, res) => {
  res.status(404).json({ success: false, message: `Route ${req.method} ${req.url} not found` });
});

// ── Global error handler ──────────────────────────────────────────────────────
app.use((err, req, res, next) => {
  console.error('Unhandled error:', err.message);
  res.status(500).json({ success: false, message: 'Internal server error' });
});

// ── Start server ──────────────────────────────────────────────────────────────
async function startServer() {
  try {
    // Current routes use MySQL directly. Redis is an optional integration.
    if (process.env.ENABLE_REDIS === 'true') {
      await connectRedis();
    }

    // Start Express server
    app.listen(PORT, () => {
      console.log(`🚀 OnionWatch API running at http://localhost:${PORT}`);
      console.log(`📋 Health check: http://localhost:${PORT}/api/health`);

      // Start Blynk poller
      if (process.env.ENABLE_BLYNK_POLLER === 'true') {
        startBlynkPoller();
      }
    });

  } catch (error) {
    console.error('❌ Failed to start server:', error);
    process.exit(1);
  }
}

startServer();
```

---

## 2) backend/routes/readings.js

```js
// src/routes/readings.js
// ─────────────────────────────────────────────────────────────────────────────
// Defines the URL paths for sensor reading endpoints.
// Route files only define WHAT url maps to WHICH controller function.
// ─────────────────────────────────────────────────────────────────────────────

const express = require('express');
const router = express.Router();
const { requireAuth } = require('../controllers/authMiddleware');
const { getReadings, getLatestReading, createReading } = require('../controllers/readingsController');

// GET  /api/readings         → fetch last 48 readings (for history chart)
// GET  /api/readings/latest  → fetch only the newest reading (for gauge cards)
// POST /api/readings         → ESP32 posts a new sensor reading here

router.get('/',        requireAuth, getReadings);
router.get('/latest',  requireAuth, getLatestReading);
router.post('/',       createReading);

module.exports = router;
```

---

## 3) backend/controllers/predictionsController.js

```js
// src/controllers/predictionsController.js
// ─────────────────────────────────────────────────────────────────────────────
// Handles all database logic for spoilage_predictions table.
// ─────────────────────────────────────────────────────────────────────────────

const pool = require('../db/connection');

// GET /api/predictions
// Returns the latest 12 spoilage predictions with their linked sensor reading data
const getPredictions = async (req, res) => {
  try {
    const [rows] = await pool.query(`
      SELECT
        reading_id,
        batch_id,
        predicted_shelf_life_days,
        spoilage_risk_level,
        CAST(spoilage_probability AS FLOAT) AS spoilage_probability,
        CAST(confidence_score     AS FLOAT) AS confidence_score,
        recommendation
      FROM spoilage_predictions
      WHERE EXISTS (
        SELECT 1 FROM batch_owners
        WHERE batch_owners.batch_id = spoilage_predictions.batch_id
          AND batch_owners.farmer_id = ?
      )
      ORDER BY reading_id DESC
      LIMIT 12
    `, [req.farmerId]);

    // Reverse so oldest prediction is first (same order as mockData)
    const predictions = rows.reverse();

    res.json({
      success: true,
      count: predictions.length,
      data: predictions,
    });

  } catch (error) {
    console.error('getPredictions error:', error.message);
    res.status(500).json({ success: false, message: 'Failed to fetch predictions' });
  }
};

// GET /api/predictions/latest
// Returns the single most recent prediction (used for the homepage banner)
const getLatestPrediction = async (req, res) => {
  try {
     const [rows] = await pool.query(`
    SELECT
      reading_id,
      batch_id,
      predicted_shelf_life_days,
      spoilage_risk_level,
      CAST(spoilage_probability AS FLOAT) AS spoilage_probability,
      CAST(confidence_score AS FLOAT) AS confidence_score,
      recommendation
    FROM spoilage_predictions
    WHERE EXISTS (
      SELECT 1 FROM batch_owners
      WHERE batch_owners.batch_id = spoilage_predictions.batch_id
        AND batch_owners.farmer_id = ?
    )
    ORDER BY reading_id DESC
    LIMIT 1
  `, [req.farmerId]);

    if (rows.length === 0) {
      return res.status(404).json({ success: false, message: 'No predictions found' });
    }

    res.json({ success: true, data: rows[0] });

  } catch (error) {
    console.error('getLatestPrediction error:', error.message);
    res.status(500).json({ success: false, message: 'Failed to fetch latest prediction' });
  }
};

// POST /api/predictions
// Called by your AI model (Python Flask) after it analyses a reading
// Body: { reading_id, batch_id, predicted_shelf_life_days, spoilage_risk_level, spoilage_probability, confidence_score, recommendation }
const createPrediction = async (req, res) => {
  try {
    const {
      reading_id,
      batch_id,
      predicted_shelf_life_days,
      spoilage_risk_level,
      spoilage_probability,
      confidence_score,
      recommendation,
    } = req.body;

    // Validate required fields
    if (!reading_id || !batch_id || !predicted_shelf_life_days || !spoilage_risk_level || spoilage_probability == null || confidence_score == null || !recommendation) {
      return res.status(400).json({
        success: false,
        message: 'Missing required fields',
      });
    }

    // Validate risk level is one of the allowed values
    if (!['LOW', 'MEDIUM', 'HIGH'].includes(spoilage_risk_level)) {
      return res.status(400).json({
        success: false,
        message: 'spoilage_risk_level must be LOW, MEDIUM, or HIGH',
      });
    }

    const [result] = await pool.query(`
      INSERT INTO spoilage_predictions
        (reading_id, batch_id, predicted_shelf_life_days, spoilage_risk_level, spoilage_probability, confidence_score, recommendation)
      VALUES (?, ?, ?, ?, ?, ?, ?)
    `, [reading_id, batch_id, predicted_shelf_life_days, spoilage_risk_level, spoilage_probability, confidence_score, recommendation]);

    res.status(201).json({
      success: true,
      message: 'Prediction saved',
      data: { id: result.insertId },
    });

  } catch (error) {
    console.error('createPrediction error:', error.message);
    res.status(500).json({ success: false, message: 'Failed to save prediction' });
  }
};

module.exports = { getPredictions, getLatestPrediction, createPrediction };
```

---

## 4) backend/controllers/authMiddleware.js

```js
// src/middleware/authMiddleware.js
// ─────────────────────────────────────────────────────────────────────────────
// Runs before any protected route (e.g. /api/profile). Reads the JWT from
// the httpOnly cookie set at login, verifies it, and attaches the farmer's
// ID to the request so controllers know WHOSE data to fetch/update.
// ─────────────────────────────────────────────────────────────────────────────

const jwt = require('jsonwebtoken');

const JWT_SECRET = process.env.JWT_SECRET;

function requireAuth(req, res, next) {
  const token = req.cookies?.token;

  if (!token) {
    return res.status(401).json({ success: false, message: 'Not logged in' });
  }

  try {
    const decoded = jwt.verify(token, JWT_SECRET);
    req.farmerId = decoded.farmerId;
    next();
  } catch (error) {
    // Covers both an invalid signature and an expired token
    return res.status(401).json({ success: false, message: 'Session expired, please log in again' });
  }
}

module.exports = { requireAuth };
```

---

## 5) backend/services/blynkPoller.js

```js
// src/services/blynkPoller.js
// ─────────────────────────────────────────────────────────────────────────────
// This service runs inside your Node.js backend.
// Every 5 seconds it fetches live sensor values from Blynk Cloud,
// then saves them into your MySQL sensor_readings table.
//
// Blynk virtual pin mapping (match your ESP32 code):
//   V0 → temperature_celsius
//   V1 → humidity_percent
//   V2 → fan state (0 or 1)  — read-only here, not saved as a reading
//   V3 → moisture_percent
//   V4 → gas_ppm
//
// How to start it: call startBlynkPoller() once in your server.js/app.js
// ─────────────────────────────────────────────────────────────────────────────

const pool = require('../db/connection');

// ── Config ────────────────────────────────────────────────────────────────────
// Put your token in .env as BLYNK_TOKEN=your_token_here
// and your batch ID as BLYNK_BATCH_ID=BATCH-001
const BLYNK_TOKEN    = process.env.BLYNK_TOKEN    || 'mlE1Ig9YvQOfKEA1OX3CSYsoLEzI7nF6';
const BATCH_ID       = process.env.BLYNK_BATCH_ID || 'BATCH-001';
const POLL_INTERVAL  = 5000; // milliseconds — matches ESP32 send interval
const BLYNK_BASE     = 'https://blynk.cloud/external/api/get';

// ── Helper: fetch one virtual pin value from Blynk ───────────────────────────
async function fetchPin(pin) {
  const url = `${BLYNK_BASE}?token=${BLYNK_TOKEN}&${pin}`;
  const res  = await fetch(url);
  if (!res.ok) throw new Error(`Blynk fetch failed for ${pin}: HTTP ${res.status}`);
  const text = await res.text();
  const val  = parseFloat(text.trim());
  if (isNaN(val)) throw new Error(`Blynk returned non-numeric value for ${pin}: "${text}"`);
  return val;
}

// ── Main poll function ────────────────────────────────────────────────────────
async function pollAndSave() {
  try {
    // 1. Fetch all 4 sensor pins from Blynk in parallel
    const [temperature, humidity, moisture, gas] = await Promise.all([
      fetchPin('V0'),  // temperature_celsius
      fetchPin('V1'),  // humidity_percent
      fetchPin('V3'),  // moisture_percent
      fetchPin('V4'),  // gas_ppm
    ]);

    console.log(
      `[Blynk] temp=${temperature}°C  hum=${humidity}%  ` +
      `moist=${moisture}%  gas=${gas}ppm`
    );

    // 2. Save to MySQL sensor_readings table
    const [result] = await pool.query(
      `INSERT INTO sensor_readings
         (batch_id, temperature_celsius, humidity_percent, moisture_percent, gas_ppm)
       VALUES (?, ?, ?, ?, ?)`,
      [BATCH_ID, temperature, humidity, moisture, gas]
    );

    console.log(`[Blynk] Saved reading id=${result.insertId} for batch ${BATCH_ID}`);

  } catch (err) {
    // Log the error but do NOT crash — poller keeps running
    console.error('[Blynk] Poll error:', err.message);
  }
}

// ── Start the poller ──────────────────────────────────────────────────────────
// Call this once from server.js after your DB connection is ready.
// Returns the interval handle so you can stop it with clearInterval() if needed.
function startBlynkPoller() {
  console.log(`[Blynk] Poller started — polling every ${POLL_INTERVAL / 1000}s`);
  console.log(`[Blynk] Token: ${BLYNK_TOKEN.slice(0, 6)}... | Batch: ${BATCH_ID}`);

  // Run immediately on start, then every POLL_INTERVAL
  pollAndSave();
  const handle = setInterval(pollAndSave, POLL_INTERVAL);
  return handle;
}

module.exports = { startBlynkPoller };
```

---

## 6) frontend-only/src/App.tsx

```tsx
import { useState, useEffect } from 'react';
import Navbar, { MobileNav, type PageKey } from './components/Navbar';
import HomePage from './pages/HomePage';
import SpoilagePage from './pages/SpoilagePage';
import AlertsPage from './pages/AlertsPage';
import HistoryPage from './pages/HistoryPage';
import ProfilePage from './pages/ProfilePage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import type { Alert } from './lib/mockData';
import { useTranslation } from 'react-i18next';
import LanguageSelector from './components/LanguageSelector';

const API_BASE = "http://localhost:8080/api";
interface Farmer {
  full_name: string;
  farm_name: string;
  profile_photo_url?: string | null;
}

function App() {
  const { t } = useTranslation();

  const [authChecked, setAuthChecked]         = useState(false);
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [showRegister, setShowRegister]       = useState(false);

  const [activePage, setActivePage] = useState<PageKey>('home');
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const unreadAlerts = alerts.filter((a) => !a.is_read).length;

  const [farmer, setFarmer] = useState<Farmer | null>(null);
  useEffect(() => {
    async function loadFarmer() {
      const res = await fetch(`${API_BASE}/profile`, {
        credentials: "include",
      });

      const json = await res.json();
      setFarmer(json.data);
    }

    if (isAuthenticated) {
      loadFarmer();
    }
  }, [isAuthenticated]);

  useEffect(() => {
    function handlePhotoUpdated(event: Event) {
      const photoUrl = (event as CustomEvent<string>).detail;
      setFarmer((current) => current ? { ...current, profile_photo_url: photoUrl } : current);
    }

    window.addEventListener('profile-photo-updated', handlePhotoUpdated);
    return () => window.removeEventListener('profile-photo-updated', handlePhotoUpdated);
  }, []);

  useEffect(() => {
    fetch(`${API_BASE}/auth/me`, {
      credentials: 'include',
    })
      .then(res => {
        setIsAuthenticated(res.ok);
        setAuthChecked(true);
      })
      .catch(() => {
        setIsAuthenticated(false);
        setAuthChecked(true);
      });
  }, []);

  function handleLoginSuccess() {
    setIsAuthenticated(true);
  }

  function handleRegisterSuccess() {
    setIsAuthenticated(true);
  }

  function handleLogout() {
    fetch(`${API_BASE}/auth/logout`, {
      method: 'POST',
      credentials: 'include',
    }).finally(() => {
      setIsAuthenticated(false);
      setActivePage('home');
    });
  }

  const handleNavigate = (page: PageKey) => {
    setActivePage(page);
    window.scrollTo(0, 0);
  };

  const renderPage = () => {
    switch (activePage) {
      case 'home':
        return <HomePage />;
      case 'spoilage':
        return <SpoilagePage />;
      case 'alerts':
        return <AlertsPage alerts={alerts} setAlerts={setAlerts} />;
      case 'history':
        return <HistoryPage />;
      case 'profile':
        return <ProfilePage />;
      default:
        return <HomePage />;
    }
  };

  if (!authChecked) {
    return (
      <div className="min-h-screen bg-stone-50 flex items-center justify-center">
        <div className="w-10 h-10 border-4 border-green-200 border-t-green-600 rounded-full animate-spin" />
      </div>
    );
  }

  if (!isAuthenticated) {
    return showRegister ? (
      <div>
        <div className="flex justify-end px-4 pt-4"><LanguageSelector /></div>
        <RegisterPage onRegisterSuccess={handleRegisterSuccess} />
        <p className="text-center text-sm text-stone-500 mt-4">
          {t('auth.alreadyAccount')}{' '}
          <button
            onClick={() => setShowRegister(false)}
            className="text-green-600 font-medium hover:underline"
          >
            {t('auth.login')}
          </button>
        </p>
      </div>
    ) : (
      <div>
        <div className="flex justify-end px-4 pt-4"><LanguageSelector /></div>
        <LoginPage onLoginSuccess={handleLoginSuccess} />
        <p className="text-center text-sm text-stone-500 mt-4">
          {t('auth.dontHaveAccount')}{' '}
          <button
            onClick={() => setShowRegister(true)}
            className="text-green-600 font-medium hover:underline"
          >
            {t('auth.createOne')}
          </button>
        </p>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50 flex">
      <Navbar activePage={activePage} onNavigate={handleNavigate} alertCount={unreadAlerts}  farmer={farmer}  onLogout={handleLogout} 
/>
      <div className="flex-1 min-w-0">
        <header className="md:hidden flex items-center justify-between px-4 py-3 bg-white border-b border-stone-200 sticky top-0 z-40">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-green-600 to-lime-500 flex items-center justify-center">
              <span className="text-white font-bold text-xs">OW</span>
            </div>
            <span className="font-bold text-stone-800 text-sm">OnionWatch</span>
          </div>
          <div className="flex items-center gap-3">
            <LanguageSelector />
            {unreadAlerts > 0 && (
              <span className="px-2 py-1 rounded-full bg-red-50 text-red-600 text-xs font-bold">
                {unreadAlerts} {t('nav.alerts')}
              </span>
            )}
          </div>
        </header>

        <main className="p-4 sm:p-6 lg:p-8 pb-24 md:pb-8 max-w-6xl mx-auto">{renderPage()}</main>
      </div>
      <MobileNav activePage={activePage} onNavigate={handleNavigate} alertCount={unreadAlerts} />
    </div>
  );
}

export default App;
```

---

## 7) frontend-only/src/pages/HomePage.tsx

```tsx
import { useState, useEffect } from 'react';
import { Droplets, Thermometer, Wind, Activity, Clock, TrendingUp } from 'lucide-react';
import GaugeCard from '../components/GaugeCard';
import { SensorReading } from '../lib/mockData';
import { useTranslation } from 'react-i18next';

const API_URL = 'http://localhost:8080/api';
interface Farmer {
  farm_name: string;
}
export default function HomePage() {
  const { t, i18n } = useTranslation();

const [readings, setReadings]     = useState<SensorReading[]>([]);
const [farmer, setFarmer]         = useState<Farmer | null>(null);
  const [loading, setLoading]       = useState(true);
  const [error, setError]           = useState('');

  useEffect(() => {
    loadData();

    const interval = setInterval(() => {
      loadData();
    }, 5000);

    return () => clearInterval(interval);
  }, []);

  async function loadData() {
    setLoading(true);
    setError('');

    try {
     const readingsRes = await fetch(API_URL + '/readings', {
  credentials: 'include',
});
      if (!readingsRes.ok) {
        setError(t('errors.readings'));
        setLoading(false);
        return;
      }
      const readingsJson = await readingsRes.json();
      setReadings(readingsJson.data || []);

    const profileRes = await fetch(API_URL + '/profile', {
  credentials: 'include',
});
      if (!profileRes.ok) {
        setError(t('errors.profile'));
        setLoading(false);
        return;
      }
      const profileJson = await profileRes.json();
      setFarmer(profileJson.data || null);

      setLoading(false);

    } catch (err) {
      console.error('loadData failed:', err);
      setError(t('errors.connection'));
      setLoading(false);
    }
  }

  const latestReading = readings[readings.length - 1];

  function formatTime(dateStr:string | null | undefined) {
    if (!dateStr) return '—';
    const date = new Date(dateStr);
    if (isNaN(date.getTime())) return '—';
    return date.toLocaleTimeString(i18n.language, {
      hour: '2-digit',
      minute: '2-digit',
    });
  }

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-4">
        <div className="w-10 h-10 border-4 border-green-200 border-t-green-600 rounded-full animate-spin" />
        <p className="text-sm text-stone-500">{t('common.loading')}</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-4">
        <p className="text-red-600 font-semibold">{error}</p>
        <button
          onClick={loadData}
          className="px-4 py-2 bg-green-600 text-white rounded-xl"
        >
          {t('common.tryAgain')}
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-stone-800">{t('dashboard.title')}</h2>
          <p className="text-sm text-stone-500 mt-1">
            {farmer ? farmer.farm_name : ''} — {t('dashboard.batch')} {latestReading ? latestReading.batch_id : 'BATCH-001'}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2 px-4 py-2 bg-green-50 rounded-xl">
            <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse-slow" />
            <span className="text-sm font-medium text-green-700">{t('dashboard.espOnline')}</span>
          </div>
          {latestReading && (
            <div className="flex items-center gap-2 px-4 py-2 bg-stone-100 rounded-xl">
              <Clock className="w-4 h-4 text-stone-500" />
              <span className="text-sm font-medium text-stone-600">
                {formatTime(latestReading.created_at)}
              </span>
            </div>
          )}
        </div>
      </div>

      {!latestReading && (
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-5 text-center">
          <p className="text-amber-700 font-medium">{t('dashboard.noReadings')}</p>
          <p className="text-sm text-amber-600 mt-1">
            {t('dashboard.noReadingsHelp')}
          </p>
        </div>
      )}

      {latestReading && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          <GaugeCard
            title={t('dashboard.moistureLevel')}
            value={latestReading.moisture_percent}
            unit="%"
            min={0}
            max={100}
            optimalMax={65}
            colorClass="bg-sky-50 text-sky-600"
            icon={<Droplets className="w-6 h-6" />}
          />
          <GaugeCard
            title={t('common.temperature')}
            value={latestReading.temperature_celsius}
            unit="°C"
            min={0}
            max={50}
            optimalMax={28}
            colorClass="bg-orange-50 text-orange-600"
            icon={<Thermometer className="w-6 h-6" />}
          />
          <GaugeCard
            title={t('dashboard.gasConcentration')}
            value={latestReading.gas_ppm}
            unit="ppm"
            min={0}
            max={1000}
            optimalMax={550}
            colorClass="bg-purple-50 text-purple-600"
            icon={<Wind className="w-6 h-6" />}
          />
           <GaugeCard
           title={t('common.humidity')}
      value={latestReading.humidity_percent}
      unit="%"
      min={0}
      max={100}
      optimalMax={70}
      colorClass="bg-teal-50 text-teal-600"
      icon={<Droplets className="w-6 h-6" />}
    />
        </div>
      )}
    </div>
  );
}
```

---

## 8) frontend-only/src/pages/SpoilagePage.tsx

```tsx
import { AlertCircle, CheckCircle2, Lightbulb, TrendingDown, Activity, Cpu, Clock } from 'lucide-react';
import { useEffect, useState } from 'react';
import { SensorReading} from '../lib/mockData';
import { SpoilagePrediction} from '../lib/mockData';
import { useTranslation } from 'react-i18next';
import { getSpoilageAdvice } from '../lib/spoilageAdvice';

const API_URL = 'http://localhost:8080/api';

export default function SpoilagePage() {
  const { t, i18n } = useTranslation();
  const [history, setHistory] = useState<
  { prediction: SpoilagePrediction; reading: SensorReading | null }[]
>([]);
  const [reading, setReading] = useState<SensorReading | null>(null);
  const [pred, setPrediction] = useState<SpoilagePrediction | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError]     = useState<string>('');

 useEffect(() => {
    loadAll();
    const interval = setInterval(loadAll, 5000);
    return () => clearInterval(interval);
  }, []);

  async function loadAll() {
    try {
      const [readingsRes, predictionsRes] = await Promise.all([
        fetch(API_URL + '/readings', { credentials: 'include' }),
        fetch(API_URL + '/predictions', { credentials: 'include' }),
      ]);
      if (!readingsRes.ok || !predictionsRes.ok) throw new Error('Request failed');
      const [readingsJson, predictionsJson] = await Promise.all([readingsRes.json(), predictionsRes.json()]);
      const readings: SensorReading[] = readingsJson.data || [];
      const predictions: SpoilagePrediction[] = predictionsJson.data || [];
      const latest = predictions[predictions.length - 1] ?? null;
      setPrediction(latest);
      setReading(latest ? [...readings].reverse().find(item => item.batch_id === latest.batch_id) ?? null : null);
      setHistory(predictions.map(prediction => ({
        prediction,
        reading: readings.find(item => String(item.id) === String(prediction.reading_id)
          && item.batch_id === prediction.batch_id) ?? null,
      })));
      setError('');
    } catch {
      setError(t('errors.connection'));
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-4">
        <div className="w-10 h-10 border-4 border-green-200 border-t-green-600 rounded-full animate-spin" />
        <p className="text-sm text-stone-500">{t('common.loading')}</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center h-96 gap-4">
        <p className="text-red-600 font-semibold">{error}</p>
        <button onClick={loadAll} className="px-4 py-2 bg-green-600 text-white rounded-xl">
          {t('common.tryAgain')}
        </button>
      </div>
    );
  }

  if (!pred) {
    return (
      <div className="flex flex-col items-center justify-center h-96 text-center">
        <AlertCircle className="w-12 h-12 text-stone-300 mb-3" />
        <p className="text-stone-500">{t('spoilage.noPrediction')}</p>
      </div>
    );
  }

  const riskStyles = {
    HIGH: {
      bg: 'from-red-500 to-rose-600',
      ring: 'border-red-200 bg-red-50 text-red-700',
      icon: AlertCircle,
      iconColor: 'text-red-500',
    },
    MEDIUM: {
      bg: 'from-amber-500 to-orange-600',
      ring: 'border-amber-200 bg-amber-50 text-amber-700',
      icon: AlertCircle,
      iconColor: 'text-amber-500',
    },
    LOW: {
      bg: 'from-green-500 to-lime-500',
      ring: 'border-green-200 bg-green-50 text-green-700',
      icon: CheckCircle2,
      iconColor: 'text-green-500',
    },
  };
  const advice = getSpoilageAdvice(pred, reading);
  const riskLevel = pred.spoilage_risk_level;
  const style = riskStyles[riskLevel as keyof typeof riskStyles] || riskStyles.LOW;
  const RiskIcon = style.icon;

  return (
    <div className="space-y-6 animate-fade-in">
      <div>
        <h2 className="text-2xl font-bold text-stone-800">{t('spoilage.title')}</h2>
        <p className="text-sm text-stone-500 mt-1">
          {t('spoilage.subtitle')}
        </p>
      </div>

      <div className="bg-white rounded-2xl border border-stone-200 overflow-hidden">
        <div className={`bg-gradient-to-r ${style.bg} px-6 py-5 text-white`}>
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="flex items-center gap-4">
              <div className="w-14 h-14 rounded-2xl bg-white/20 flex items-center justify-center backdrop-blur">
                <Cpu className="w-7 h-7" />
              </div>
              <div>
                <p className="text-xs uppercase tracking-wider opacity-80 font-medium">{t('spoilage.predictedShelf')}</p>
                <div className="flex items-baseline gap-2 mt-0.5">
                  <span className="text-4xl font-bold">{pred.predicted_shelf_life_days}</span>
                  <span className="text-base opacity-90">{t('common.daysRemaining')}</span>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="bg-white/20 backdrop-blur rounded-xl px-4 py-2">
                <p className="text-xs opacity-80">{t('common.batch')}</p>
                <p className="text-sm font-bold">{pred.batch_id}</p>
              </div>
              <div className="bg-white/20 backdrop-blur rounded-xl px-4 py-2">
                <p className="text-xs opacity-80">{t('common.model')}</p>
                <p className="text-sm font-bold">onion-spoiler-v1</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
```

---

## 9) aimodel/service/app.py

```python
import os
import tempfile
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

MODEL_PATH_LOCAL = os.path.join(os.path.dirname(__file__), '..', 'onionAI', 'onionwatch_ann.keras')
MODEL_S3_URL = os.environ.get('MODEL_S3_URL')

app = FastAPI(title="OnionWatch Model Service")
model = None

class PredictRequest(BaseModel):
    features: list

class PredictResponse(BaseModel):
    prediction: list


def download_model(url: str) -> str:
    # supports http(s) or a direct download URL
    resp = requests.get(url, stream=True)
    if resp.status_code != 200:
        raise RuntimeError(f"Failed to download model: HTTP {resp.status_code}")
    fd, tmp_path = tempfile.mkstemp(suffix=".keras")
    with os.fdopen(fd, 'wb') as f:
        for chunk in resp.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)
    return tmp_path


@app.on_event("startup")
async def load_model():
    global model
    try:
        from tensorflow import keras
    except Exception as e:
        raise RuntimeError("TensorFlow not installed or failed to import: " + str(e))

    load_path = None
    if MODEL_S3_URL:
        try:
            load_path = download_model(MODEL_S3_URL)
        except Exception as e:
            raise RuntimeError(f"Could not download model from MODEL_S3_URL: {e}")
    elif os.path.exists(MODEL_PATH_LOCAL):
        load_path = MODEL_PATH_LOCAL

    if not load_path:
        raise RuntimeError("No model available. Set MODEL_S3_URL or include the model file in the repo.")

    model = keras.models.load_model(load_path)
    print("Model loaded from", load_path)


@app.get("/health")
async def health():
    return {"ok": True}


@app.post("/predict", response_model=PredictResponse)
async def predict(req: PredictRequest):
    global model
    if model is None:
        raise HTTPException(status_code=500, detail="Model not loaded")
    import numpy as np
    x = np.array(req.features, dtype=float)
    if x.ndim == 1:
        x = x.reshape(1, -1)
    preds = model.predict(x)
    return {"prediction": preds.tolist()}
```

---

## Submission note
This file is a clean submission copy of the relevant source code. No original project files were edited, moved, or modified.
