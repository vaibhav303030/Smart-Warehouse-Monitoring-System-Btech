// src/routes/profileRoutes.js
const express = require('express');
const multer = require('multer');
const fs = require('fs');
const path = require('path');
const router = express.Router();
const { getProfile, updateProfile, uploadProfilePhoto } = require('../controllers/profileController');
const { requireAuth } = require('../controllers/authMiddleware');

const uploadDirectory = path.join(__dirname, '..', 'uploads', 'profiles');
fs.mkdirSync(uploadDirectory, { recursive: true });

const upload = multer({
	storage: multer.diskStorage({
		destination: uploadDirectory,
		filename: (req, file, callback) => {
			const extension = path.extname(file.originalname).toLowerCase();
			callback(null, `farmer-${req.farmerId}-${Date.now()}${extension}`);
		},
	}),
	limits: { fileSize: 5 * 1024 * 1024 },
	fileFilter: (req, file, callback) => {
		if (file.mimetype.startsWith('image/')) callback(null, true);
		else callback(new Error('Only image files are allowed'));
	},
});

// requireAuth runs FIRST on both routes -- if there's no valid cookie,
// the request is rejected with 401 before it ever reaches the controller
router.get('/', requireAuth, getProfile);
router.put('/', requireAuth, updateProfile);
router.post('/photo', requireAuth, upload.single('photo'), uploadProfilePhoto);

module.exports = router;