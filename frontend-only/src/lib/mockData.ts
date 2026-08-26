// ─── Types ──────────────────────────────────────────────────────────────────

export type FarmerProfile = {
  id: string;
  full_name: string;
  farm_name: string;
  location: string;
  phone: string | null;
  email: string | null;
  farm_size_acres: number;
  years_of_experience: number;
  created_at: string;
  profile_photo_url?: string | null;
};

export type SensorReading = {
  id: string;
  moisture_percent: number;
  temperature_celsius: number;
  gas_ppm: number;
  humidity_percent: number;
  batch_id: string;
  created_at: string;
};

export type SpoilagePrediction = {
  id: string;
  reading_id: string;
  batch_id: string;
  predicted_shelf_life_days: number;
  spoilage_risk_level: string;
  spoilage_probability: number;
  confidence_score: number;
  recommendation: string;
  created_at: string;
};

export type Alert = {
  id: string;
  alert_type: string;
  severity: string;
  title: string;
  message: string;
  is_read: boolean;
  created_at: string;
};








