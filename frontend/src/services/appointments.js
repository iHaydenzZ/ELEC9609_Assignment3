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

  getDoctorSlots: async ({ doctorId, date }) => {
    const response = await api.get('/appointments/doctor-available-slots', {
      params: { doctor_id: doctorId, date },
    });
    return response.data;
  },

  // Placeholder methods for future enhancements; keep interface stable
  bookAppointment: async () => ({ data: null }),
  cancelAppointment: async () => ({ data: null }),
  getPatientAppointments: async () => ({ data: [] }),
  getDoctorSchedule: async () => ({ data: [] }),
  updateAvailability: async () => ({ data: null }),
  addExceptionDay: async () => ({ data: null }),
};
