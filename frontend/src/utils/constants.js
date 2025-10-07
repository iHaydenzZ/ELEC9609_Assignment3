export const ROUTES = {
  HOME: '/',
  LOGIN: '/login',
  REGISTER: '/register',
  PATIENT_DASHBOARD: '/patient-dashboard',
  DOCTOR_DASHBOARD: '/doctor-dashboard',
  ADMIN: '/admin',
};

export const SESSION_TIMEOUT = Number(process.env.REACT_APP_SESSION_TIMEOUT || 30 * 60 * 1000);

export const POLLING_INTERVAL = Number(process.env.REACT_APP_POLLING_INTERVAL || 30_000);
