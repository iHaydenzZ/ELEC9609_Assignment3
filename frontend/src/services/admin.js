import api from './api';

const unwrap = (response, fallbackMessage) => {
  if (response?.data?.ok) {
    return response.data;
  }
  const message = response?.data?.error?.message || fallbackMessage || 'Unexpected server response';
  const error = new Error(message);
  error.response = response;
  throw error;
};

/*
* 就是把后端统一的 { ok: true|false, data|error } 包装拆开：如果 response.data.ok 为真，就返回整个响应体；
* 否则提取 response.data.error.message（没有就用你传入的备用文案），构造一个 Error 并抛出
* */
export const adminService = {
  listDoctors: async () => {
    const response = await api.get('/admin/doctors');
    return unwrap(response, 'Unable to load doctors');
  },

  listPatients: async () => {
    const response = await api.get('/admin/patients');
    return unwrap(response, 'Unable to load patients');
  },

  getDoctor: async (doctorId) => {
    const response = await api.get(`/admin/doctors/${doctorId}`);
    return unwrap(response, 'Unable to load doctor details');
  },

  updateDoctor: async (doctorId, payload) => {
    const response = await api.patch(`/admin/doctors/${doctorId}`, payload);
    const data = unwrap(response, 'Unable to update doctor details');
    return data.data;
  },

  listAppointments: async (params = {}) => {
    const response = await api.get('/admin/appointments', { params });
    return unwrap(response, 'Unable to load appointments');
  },

  getAppointment: async (appointmentId) => {
    const response = await api.get(`/admin/appointments/${appointmentId}`);
    return unwrap(response, 'Unable to load appointment details');
  },

  updateAppointment: async (appointmentId, payload) => {
    const response = await api.patch(`/admin/appointments/${appointmentId}`, payload);
    const data = unwrap(response, 'Unable to update appointment');
    return data.data;
  },
};

