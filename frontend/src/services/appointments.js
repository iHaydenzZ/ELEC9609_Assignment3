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

  // Placeholder methods for future enhancements; keep interface stable
  searchAvailableSlots: async () => ({ data: [] }),
  bookAppointment: async () => ({ data: null }),
  cancelAppointment: async () => ({ data: null }),
  getPatientAppointments: async () => ({ data: [] }),
  getDoctorSchedule: async () => ({ data: [] }),
  updateAvailability: async () => ({ data: null }),
  addExceptionDay: async () => ({ data: null }),
};
