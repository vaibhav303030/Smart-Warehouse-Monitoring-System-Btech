// backend/db/connection.js

const mysql = require('mysql2/promise');
require('dotenv').config();

const pool = mysql.createPool({
  host: process.env.DB_HOST,
  user: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
  port: Number(process.env.DB_PORT),

  ssl: {
    rejectUnauthorized: false
  },

  waitForConnections: true,
  connectionLimit: 10,
  queueLimit: 0,
});

// Quick check on startup
pool.getConnection()
  .then((conn) => {
    console.log('✅ Aiven MySQL Database Connected');
    conn.release();
  })
  .catch((err) => {
    console.log('❌ Database Connection Failed:', err.message);
  });

module.exports = pool;