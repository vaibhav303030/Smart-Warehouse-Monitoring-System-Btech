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