import api from './api';

export const appointmentsService = {
  create: async (payload) => {
    const response = await api.post('/appointments', payload);
    return response.data;
  },

  listMine: async () => {
    const response = await api.get('/appointments/my');
    return response.data;
  },

  searchAvailableSlots: async (params = {}) => {
    const response = await api.get('/appointments/available-summary', { params });
    return response.data;
  },

  getDoctorSlots: async ({ doctorId, date, clinic }) => {
    const params = { doctor_id: doctorId, date };
    if (clinic) params.clinic = clinic;
    const response = await api.get('/appointments/doctor-available-slots', { params });
    return response.data;
  },

  getDoctorSchedule: async (doctorId, date) => {
    const params = {};
    if (doctorId) {
      params.doctor_id = doctorId;
    }
    if (date) {
      params.date = date;
    }
    const response = await api.get('/appointments/doctor-schedule', { params });
    return response.data;
  },

  cancel: async (appointmentId) => {
    const response = await api.post(`/appointments/${appointmentId}/cancel`);
    return response.data;
  },

  listSpecialties: async () => {
    const response = await api.get('/specialties');
    return response.data;
  },

  listClinics: async (params = {}) => {
    const response = await api.get('/clinics', { params });
    return response.data;
  },

  // Placeholder methods for future enhancements; keep interface stable
  bookAppointment: async () => ({ data: null }),
  getPatientAppointments: async () => ({ data: [] }),
  updateAvailability: async () => ({ data: null }),
  addExceptionDay: async () => ({ data: null }),
};
