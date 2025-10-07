import React from 'react';
import { Routes, Route } from 'react-router-dom';
import { ToastContainer } from 'react-toastify';
import Header from './components/common/Header';
import Footer from './components/common/Footer';
import HomePage from './pages/HomePage';
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import PatientDashboard from './pages/PatientDashboard';
import DoctorDashboard from './pages/DoctorDashboard';
import AdminPanel from './pages/AdminPanel';
import ProtectedRoute from './components/auth/ProtectedRoute';
import { ROUTES } from './utils/constants';

const App = () => (
  <>
    <Header />
    <Routes>
      <Route path={ROUTES.HOME} element={<HomePage />} />
      <Route path={ROUTES.LOGIN} element={<LoginPage />} />
      <Route path={ROUTES.REGISTER} element={<RegisterPage />} />
      <Route element={<ProtectedRoute />}>
        <Route path={ROUTES.PATIENT_DASHBOARD} element={<PatientDashboard />} />
      </Route>
      <Route element={<ProtectedRoute requiredRole="Doctor" />}>
        <Route path={ROUTES.DOCTOR_DASHBOARD} element={<DoctorDashboard />} />
      </Route>
      <Route element={<ProtectedRoute requiredRole="Admin" />}>
        <Route path={ROUTES.ADMIN} element={<AdminPanel />} />
      </Route>
    </Routes>
    <Footer />
    <ToastContainer position="top-right" autoClose={4000} />
  </>
);

export default App;
