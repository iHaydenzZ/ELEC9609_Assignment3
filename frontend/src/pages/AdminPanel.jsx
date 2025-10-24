import React, { useCallback, useEffect, useState } from 'react';
import {
  Box,
  Button,
  Chip,
  CircularProgress,
  Container,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  FormControl,
  InputLabel,
  List,
  ListItemButton,
  ListItemText,
  MenuItem,
  Paper,
  Select,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { toast } from 'react-toastify';
import { adminService } from '../services/admin';
import { useDebounce } from '../hooks/useDebounce';

const ADMIN_SIDEBAR_ITEMS = [
  { id: 'overview', label: 'Dashboard Overview', disabled: false },
  { id: 'doctors', label: 'Doctor Profiles', disabled: false },
  { id: 'patients', label: 'Patient Records', disabled: false },
  { id: 'appointments', label: 'Appointment Management', disabled: false },
];

const APPOINTMENT_STATUS_OPTIONS = [
  { value: 'all', label: 'All statuses' },
  { value: 'waiting', label: 'Waiting' },
  { value: 'finished', label: 'Finished' },
];

const BILLING_STATUS_OPTIONS = [
  { value: 'all', label: 'All billing statuses' },
  { value: 'paid', label: 'Paid' },
  { value: 'unpaid', label: 'Unpaid' },
];

const statusColorMap = {
  waiting: 'info',
  finished: 'success',
};

const billingColorMap = {
  paid: 'success',
  unpaid: 'warning',
};

const toDateTimeLocal = (isoString) => {
  if (!isoString) {
    return '';
  }
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return '';
  }
  const tzOffsetMs = date.getTimezoneOffset() * 60000;
  const local = new Date(date.getTime() - tzOffsetMs);
  return local.toISOString().slice(0, 16);
};

const fromDateTimeLocal = (localValue) => {
  if (!localValue) {
    return null;
  }
  const date = new Date(localValue);
  if (Number.isNaN(date.getTime())) {
    return null;
  }
  return date.toISOString();
};

const formatDateTime = (isoString) => {
  if (!isoString) {
    return '—';
  }
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return '—';
  }
  return date.toLocaleString();
};

const formatCurrency = (amount, currency = 'AUD') => {
  const value = Number(amount);
  if (Number.isNaN(value)) {
    return `${currency} 0.00`;
  }
  try {
    return new Intl.NumberFormat(undefined, { style: 'currency', currency }).format(value);
  } catch {
    return `${currency} ${value.toFixed(2)}`;
  }
};

const formatDate = (isoString) => {
  if (!isoString) {
    return '--';
  }
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) {
    return '--';
  }
  return date.toLocaleDateString();
};

const buildDoctorFormState = () => ({
  name: '',
  email: '',
  phone: '',
  gender: '',
  role: 'Doctor',
  experience: '',
  specialtyId: '',
});

const buildAppointmentFormState = (appointment) => ({
  status: appointment?.status || 'waiting',
  billingStatus: appointment?.billingStatus || 'unpaid',
  fee:
    appointment?.fee !== undefined && appointment?.fee !== null && !Number.isNaN(Number(appointment.fee))
      ? String(appointment.fee)
      : '',
  currency: appointment?.currency || 'AUD',
  paidAt: toDateTimeLocal(appointment?.paidAt),
});

const AdminPanel = () => {
  const [activeSection, setActiveSection] = useState('overview');
  const [doctors, setDoctors] = useState([]);
  const [doctorsLoading, setDoctorsLoading] = useState(true);
  const [selectedDoctor, setSelectedDoctor] = useState(null);
  const [formState, setFormState] = useState(buildDoctorFormState);
  const [doctorSaving, setDoctorSaving] = useState(false);
  const [appointments, setAppointments] = useState([]);
  const [appointmentsLoading, setAppointmentsLoading] = useState(false);
  const [patients, setPatients] = useState([]);
  const [patientsLoading, setPatientsLoading] = useState(false);
  const [appointmentFilters, setAppointmentFilters] = useState({
    status: 'all',
    billingStatus: 'all',
    patient: '',
    startDate: '',
    endDate: '',
  });
  const [patientSearch, setPatientSearch] = useState('');
  const debouncedPatientSearch = useDebounce(patientSearch, 400);
  const [selectedAppointment, setSelectedAppointment] = useState(null);
  const [appointmentForm, setAppointmentForm] = useState(() => buildAppointmentFormState(null));
  const [appointmentSaving, setAppointmentSaving] = useState(false);

  const loadDoctors = useCallback(async () => {
    setDoctorsLoading(true);
    try {
      const response = await adminService.listDoctors();
      setDoctors(response.data || []);
    } catch (error) {
      const message = error.response?.data?.error?.message || error.message || 'Failed to load doctors';
      toast.error(message);
    } finally {
      setDoctorsLoading(false);
    }
  }, []);

const loadAppointments = useCallback(async (filters = {}) => {
    setAppointmentsLoading(true);
    try {
      const params = {};
      if (filters.status && filters.status !== 'all') {
        params.status = filters.status;
      }
      if (filters.billingStatus && filters.billingStatus !== 'all') {
        params.billingStatus = filters.billingStatus;
      }
      if (filters.patient) {
        params.patient = filters.patient;
      }
      if (filters.startDate) {
        params.startDate = filters.startDate;
      }
      if (filters.endDate) {
        params.endDate = filters.endDate;
      }
      const response = await adminService.listAppointments(params);
      setAppointments(response.data || []);
    } catch (error) {
      const message = error.response?.data?.error?.message || error.message || 'Failed to load appointments';
      toast.error(message);
    } finally {
      setAppointmentsLoading(false);
    }
  }, []);

  const loadPatients = useCallback(async () => {
    setPatientsLoading(true);
    try {
      const response = await adminService.listPatients();
      setPatients(response.data || []);
    } catch (error) {
      const message = error.response?.data?.error?.message || error.message || 'Failed to load patients';
      toast.error(message);
    } finally {
      setPatientsLoading(false);
    }
  }, []);
  useEffect(() => {
    loadDoctors();
  }, [loadDoctors]);

  useEffect(() => {
    setAppointmentFilters((prev) => {
      const nextPatient = debouncedPatientSearch || '';
      if ((prev.patient || '') === nextPatient) {
        return prev;
      }
      return { ...prev, patient: nextPatient };
    });
  }, [debouncedPatientSearch]);

  useEffect(() => {
    if (activeSection === 'appointments' || activeSection === 'overview') {
      loadAppointments(appointmentFilters);
    }
  }, [activeSection, appointmentFilters, loadAppointments]);

  useEffect(() => {
    if (activeSection === 'patients') {
      loadPatients();
    }
  }, [activeSection, loadPatients]);

  const handleDoctorEdit = (doctor) => {
    setSelectedDoctor(doctor);
    setFormState({
      name: doctor.name || '',
      email: doctor.email || '',
      phone: doctor.phone || '',
      gender: doctor.gender || '',
      role: doctor.role || 'Doctor',
      experience: doctor.experience || '',
      specialtyId: doctor.specialty?.id ? String(doctor.specialty.id) : '',
    });
  };

  const handleDoctorDialogClose = () => {
    setSelectedDoctor(null);
    setFormState(buildDoctorFormState());
  };

  const handleDoctorFieldChange = (field) => (event) => {
    setFormState((prev) => ({
      ...prev,
      [field]: event.target.value,
    }));
  };

  const handleDoctorSubmit = async () => {
    if (!selectedDoctor) {
      return;
    }

    const trimmedName = formState.name.trim();
    const trimmedEmail = formState.email.trim();
    const trimmedPhone = formState.phone.trim();
    const normalizedGender = formState.gender.trim();
    const normalizedRole = (formState.role || 'Doctor').trim() || 'Doctor';
    const trimmedExperience = formState.experience.trim();
    const specialtyInput = formState.specialtyId.trim();

    if (!trimmedName) {
      toast.error('Name is required');
      return;
    }

    if (!trimmedEmail) {
      toast.error('Email is required');
      return;
    }

    if (!trimmedPhone) {
      toast.error('Phone is required');
      return;
    }

    if (normalizedGender && !['Male', 'Female'].includes(normalizedGender)) {
      toast.error('Gender must be "Male" or "Female"');
      return;
    }

    if (normalizedRole && !['Doctor', 'Patient', 'Admin'].includes(normalizedRole)) {
      toast.error('Role must be Doctor, Patient, or Admin');
      return;
    }

    let specialtyIdPayload = null;
    if (specialtyInput) {
      const parsedSpecialty = Number(specialtyInput);
      if (!Number.isInteger(parsedSpecialty)) {
        toast.error('Specialty ID must be an integer');
        return;
      }
      specialtyIdPayload = parsedSpecialty;
    }

    const payload = {};

    if (trimmedName !== (selectedDoctor.name || '')) {
      payload.name = trimmedName;
    }
    if (trimmedEmail !== (selectedDoctor.email || '')) {
      payload.email = trimmedEmail;
    }
    if (trimmedPhone !== (selectedDoctor.phone || '')) {
      payload.phone = trimmedPhone;
    }
    if (normalizedGender !== (selectedDoctor.gender || '')) {
      payload.gender = normalizedGender;
    }
    if (normalizedRole !== (selectedDoctor.role || '')) {
      payload.role = normalizedRole;
    }
    if (trimmedExperience !== (selectedDoctor.experience || '')) {
      payload.experience = trimmedExperience;
    }

    const initialSpecialtyId = selectedDoctor.specialty?.id ? String(selectedDoctor.specialty.id) : '';
    if (specialtyInput !== initialSpecialtyId) {
      payload.specialtyId = specialtyInput === '' ? null : specialtyIdPayload;
    }

    if (Object.keys(payload).length === 0) {
      toast.info('No changes to save');
      handleDoctorDialogClose();
      return;
    }

    setDoctorSaving(true);
    try {
      const updatedDoctor = await adminService.updateDoctor(selectedDoctor.id, payload);
      setDoctors((prev) =>
        prev.map((doc) => (doc.id === updatedDoctor.id ? updatedDoctor : doc))
      );
      toast.success('Doctor profile updated');
      handleDoctorDialogClose();
    } catch (error) {
      const message = error.response?.data?.error?.message || error.message || 'Update failed';
      toast.error(message);
    } finally {
      setDoctorSaving(false);
    }
  };

  const handleAppointmentFilterChange = (field) => (event) => {
    const value = event.target.value;
    setAppointmentFilters((prev) => {
      if (prev[field] === value) {
        return prev;
      }
      return { ...prev, [field]: value };
    });
  };

  const handlePatientSearchChange = (event) => {
    setPatientSearch(event.target.value);
  };

  const handleAppointmentEdit = (appointment) => {
    setSelectedAppointment(appointment);
    setAppointmentForm(buildAppointmentFormState(appointment));
  };

  const handleAppointmentDialogClose = () => {
    setSelectedAppointment(null);
    setAppointmentForm(buildAppointmentFormState(null));
  };

  const handleAppointmentFormChange = (field) => (event) => {
    setAppointmentForm((prev) => ({
      ...prev,
      [field]: event.target.value,
    }));
  };

  const handleAppointmentSubmit = async () => {
    if (!selectedAppointment) {
      return;
    }

    const payload = {};

    if ((appointmentForm.status || '') !== (selectedAppointment.status || '')) {
      payload.status = appointmentForm.status;
    }

    if ((appointmentForm.billingStatus || '') !== (selectedAppointment.billingStatus || '')) {
      payload.billingStatus = appointmentForm.billingStatus;
    }

    const normalizedCurrency = (appointmentForm.currency || '').trim().toUpperCase();
    const initialCurrency = (selectedAppointment.currency || '').trim().toUpperCase();
    if (normalizedCurrency && normalizedCurrency !== initialCurrency) {
      if (normalizedCurrency.length !== 3) {
        toast.error('Currency must be a 3-letter code (e.g., AUD)');
        return;
      }
      payload.currency = normalizedCurrency;
    }

    const initialFee =
      selectedAppointment.fee !== undefined && selectedAppointment.fee !== null
        ? String(selectedAppointment.fee)
        : '';
    if (appointmentForm.fee !== initialFee) {
      if (appointmentForm.fee === '') {
        payload.fee = 0;
      } else {
        const parsedFee = Number(appointmentForm.fee);
        if (!Number.isFinite(parsedFee)) {
          toast.error('Fee must be a valid number');
          return;
        }
        if (parsedFee < 0) {
          toast.error('Fee cannot be negative');
          return;
        }
        payload.fee = parsedFee;
      }
    }

    const initialPaidAt = toDateTimeLocal(selectedAppointment.paidAt);
    if (appointmentForm.paidAt !== initialPaidAt) {
      const isoValue = fromDateTimeLocal(appointmentForm.paidAt);
      if (appointmentForm.paidAt && !isoValue) {
        toast.error('Paid at time must be a valid date-time');
        return;
      }
      payload.paidAt = isoValue;
    }

    if (Object.keys(payload).length === 0) {
      toast.info('No changes to save');
      handleAppointmentDialogClose();
      return;
    }

    setAppointmentSaving(true);
    try {
      const updatedAppointment = await adminService.updateAppointment(selectedAppointment.id, payload);
      setAppointments((prev) =>
        prev.map((appointment) => (appointment.id === updatedAppointment.id ? updatedAppointment : appointment))
      );
      toast.success('Appointment updated');
      handleAppointmentDialogClose();
    } catch (error) {
      const message = error.response?.data?.error?.message || error.message || 'Failed to update appointment';
      toast.error(message);
    } finally {
      setAppointmentSaving(false);
    }
  };

  const handleAppointmentFilterReset = () => {
    setPatientSearch('');
    setAppointmentFilters({
      status: 'all',
      billingStatus: 'all',
      patient: '',
      startDate: '',
      endDate: '',
    });
  };

  const handleSectionSelect = (sectionId) => {
    setActiveSection(sectionId);
    if (sectionId === 'doctors') {
      loadDoctors();
    }
    if (sectionId === 'patients') {
      loadPatients();
    }
  };

  const renderDoctorName = (doctor) => {
    return doctor.name || 'Unnamed Doctor';
  };

const renderOverviewSection = () => (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom sx={{ fontWeight: 600, color: '#1976d2', mb: 1 }}>
        Dashboard Overview
      </Typography>
      <Typography variant="body2" color="text.secondary">
        Quick snapshot of the records that power scheduling and reporting.
      </Typography>
      <Stack spacing={3} direction={{ xs: 'column', md: 'row' }} sx={{ mt: 3 }}>
        <Paper elevation={1} sx={{ flex: 1, p: 3, borderRadius: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" sx={{ textTransform: 'uppercase', letterSpacing: 1, mb: 2 }}>
            Doctor Profiles
          </Typography>
          <Box sx={{ minHeight: 96, display: 'flex', alignItems: 'center' }}>
            {doctorsLoading ? (
              <CircularProgress size={32} />
            ) : (
              <Typography variant="h3" sx={{ fontWeight: 700 }}>
                {doctors.length}
              </Typography>
            )}
          </Box>
          <Typography variant="body2" color="text.secondary">
            Total active doctor records available for scheduling.
          </Typography>
        </Paper>
        <Paper elevation={1} sx={{ flex: 1, p: 3, borderRadius: 2 }}>
          <Typography variant="subtitle2" color="text.secondary" sx={{ textTransform: 'uppercase', letterSpacing: 1, mb: 2 }}>
            Appointments
          </Typography>
          <Box sx={{ minHeight: 96, display: 'flex', alignItems: 'center' }}>
            {appointmentsLoading ? (
              <CircularProgress size={32} />
            ) : (
              <Typography variant="h3" sx={{ fontWeight: 700 }}>
                {appointments.length}
              </Typography>
            )}
          </Box>
          <Typography variant="body2" color="text.secondary">
            Appointments currently loaded in the admin workspace.
          </Typography>
        </Paper>
      </Stack>
    </Container>
  );

  const renderPatientsSection = () => (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom sx={{ fontWeight: 600, color: '#1976d2', mb: 1 }}>
        Patient Records
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        View legacy patient profiles synced for administration.
      </Typography>
      <Paper elevation={1} sx={{ p: 3, borderRadius: 2 }}>
        {patientsLoading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 6 }}>
            <CircularProgress />
          </Box>
        ) : patients.length === 0 ? (
          <Typography variant="body2" color="text.secondary">
            No patient records were returned from the legacy schema.
          </Typography>
        ) : (
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>Name</TableCell>
                <TableCell>Email</TableCell>
                <TableCell>Phone</TableCell>
                <TableCell>Gender</TableCell>
                <TableCell>Date of Birth</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {patients.map((patient) => (
                <TableRow key={patient.id} hover>
                  <TableCell>{patient.name || 'Unnamed Patient'}</TableCell>
                  <TableCell>{patient.email || '--'}</TableCell>
                  <TableCell>{patient.phone || '--'}</TableCell>
                  <TableCell>{patient.gender || '--'}</TableCell>
                  <TableCell>{formatDate(patient.dateOfBirth)}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </Paper>
    </Container>
  );

const renderPlaceholderSection = () => (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom sx={{ fontWeight: 600, color: '#1976d2', mb: 3 }}>
        Module Under Construction
      </Typography>
      <Paper elevation={1} sx={{ p: 3, borderRadius: 2 }}>
        <Typography variant="body1" color="text.secondary">
          This module is not yet available. Use the navigation to access Doctor Profiles or Appointment Management.
        </Typography>
      </Paper>
    </Container>
  );

  const renderDoctorsSection = () => (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom sx={{ fontWeight: 600, color: '#1976d2', mb: 1 }}>
        Doctor Profiles
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Review and update the core contact, specialty, and role information for each doctor.
      </Typography>
      <Paper elevation={2} sx={{ p: 3, borderRadius: 2 }}>
        {doctorsLoading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 6 }}>
            <CircularProgress />
          </Box>
        ) : doctors.length === 0 ? (
          <Typography variant="body1" color="text.secondary">
            No doctors available yet.
          </Typography>
        ) : (
          <Box sx={{ overflowX: 'auto' }}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>Doctor</TableCell>
                  <TableCell>Email</TableCell>
                  <TableCell>Phone</TableCell>
                  <TableCell>Specialty</TableCell>
                  <TableCell>Role</TableCell>
                  <TableCell>Gender</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {doctors.map((doctor) => (
                  <TableRow key={doctor.id} hover>
                    {/*这里是组装Doctor的名字*/}
                    <TableCell sx={{ minWidth: 180 }}>{renderDoctorName(doctor)}</TableCell>
                    <TableCell sx={{ minWidth: 200 }}>{doctor.email || 'N/A'}</TableCell>
                    <TableCell>{doctor.phone || 'N/A'}</TableCell>
                    <TableCell>{doctor.specialty?.name || 'Unassigned'}</TableCell>
                    <TableCell>{doctor.role || 'N/A'}</TableCell>
                    <TableCell>{doctor.gender || 'N/A'}</TableCell>
                    <TableCell align="right">
                      <Button variant="outlined" size="small" onClick={() => handleDoctorEdit(doctor)}>
                        Edit
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box>
        )}
      </Paper>
    </Container>
  );

  const renderAppointmentsSection = () => (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom sx={{ fontWeight: 600, color: '#1976d2', mb: 1 }}>
        Appointment Management
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Monitor bookings, adjust statuses, and reconcile billing records.
      </Typography>

      <Paper elevation={1} sx={{ p: 3, borderRadius: 2, mb: 3 }}>
        <Stack
          direction={{ xs: 'column', md: 'row' }}
          spacing={2}
          alignItems={{ xs: 'stretch', md: 'center' }}
          flexWrap="wrap"
        >
          <FormControl size="small" sx={{ minWidth: 160 }}>
            <InputLabel id="appointment-status-filter">Status</InputLabel>
            <Select
              labelId="appointment-status-filter"
              label="Status"
              value={appointmentFilters.status}
              onChange={handleAppointmentFilterChange('status')}
            >
              {APPOINTMENT_STATUS_OPTIONS.map((option) => (
                <MenuItem key={option.value} value={option.value}>
                  {option.label}
                </MenuItem>
              ))}
            </Select>
          </FormControl>

          <FormControl size="small" sx={{ minWidth: 180 }}>
            <InputLabel id="appointment-billing-filter">Billing Status</InputLabel>
            <Select
              labelId="appointment-billing-filter"
              label="Billing Status"
              value={appointmentFilters.billingStatus}
              onChange={handleAppointmentFilterChange('billingStatus')}
            >
              {BILLING_STATUS_OPTIONS.map((option) => (
                <MenuItem key={option.value} value={option.value}>
                  {option.label}
                </MenuItem>
              ))}
            </Select>
          </FormControl>

          <TextField
            label="Patient name or email"
            value={patientSearch}
            onChange={handlePatientSearchChange}
            size="small"
            sx={{ minWidth: 220 }}
          />

          <TextField
            label="Start date"
            type="date"
            size="small"
            value={appointmentFilters.startDate}
            onChange={handleAppointmentFilterChange('startDate')}
            InputLabelProps={{ shrink: true }}
          />
          <TextField
            label="End date"
            type="date"
            size="small"
            value={appointmentFilters.endDate}
            onChange={handleAppointmentFilterChange('endDate')}
            InputLabelProps={{ shrink: true }}
          />

          <Box sx={{ flexGrow: 1 }} />

          <Button variant="text" size="small" onClick={handleAppointmentFilterReset} sx={{ alignSelf: 'flex-start' }}>
            Reset filters
          </Button>
        </Stack>
      </Paper>

      <Paper elevation={2} sx={{ p: 3, borderRadius: 2 }}>
        {appointmentsLoading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 6 }}>
            <CircularProgress />
          </Box>
        ) : appointments.length === 0 ? (
          <Typography variant="body1" color="text.secondary">
            No appointments match the current filters.
          </Typography>
        ) : (
          <Box sx={{ overflowX: 'auto' }}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>ID</TableCell>
                  <TableCell>Patient</TableCell>
                  <TableCell>Doctor</TableCell>
                  <TableCell>Schedule</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Billing</TableCell>
                  <TableCell>Fee</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {appointments.map((appointment) => (
                  <TableRow key={appointment.id} hover>
                    <TableCell>{appointment.id}</TableCell>
                    <TableCell sx={{ minWidth: 200 }}>
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {appointment.patient?.name || 'Unnamed Patient'}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {appointment.patient?.email || 'N/A'}
                      </Typography>
                    </TableCell>
                    <TableCell sx={{ minWidth: 200 }}>
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {appointment.doctor?.name || 'Unassigned'}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {appointment.doctor?.email || 'N/A'}
                      </Typography>
                    </TableCell>
                    <TableCell sx={{ minWidth: 200 }}>
                      <Typography variant="body2">{formatDateTime(appointment.startTime)}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        Created {formatDateTime(appointment.createdAt)}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      <Chip
                        label={appointment.status.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase())}
                        color={statusColorMap[appointment.status] || 'default'}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>
                      <Stack spacing={1}>
                        <Chip
                          label={appointment.billingStatus.replace(/\b\w/g, (c) => c.toUpperCase())}
                          color={billingColorMap[appointment.billingStatus] || 'default'}
                          size="small"
                        />
                        <Typography variant="caption" color="text.secondary">
                          {appointment.paidAt ? `Paid ${formatDateTime(appointment.paidAt)}` : 'Not paid yet'}
                        </Typography>
                      </Stack>
                    </TableCell>
                    <TableCell>{formatCurrency(appointment.fee, appointment.currency)}</TableCell>
                    <TableCell align="right">
                      <Button variant="outlined" size="small" onClick={() => handleAppointmentEdit(appointment)}>
                        Review
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </Box>
        )}
      </Paper>
    </Container>
  );

  const renderMainContent = () => {
    if (activeSection === 'overview') {
      return renderOverviewSection();
    }
  if (activeSection === 'doctors') {
    return renderDoctorsSection();
  }
  if (activeSection === 'patients') {
    return renderPatientsSection();
  }
  if (activeSection === 'appointments') {
    return renderAppointmentsSection();
  }
    return renderPlaceholderSection();
  };

  return (
    <>
      <Box sx={{ display: 'flex', minHeight: '100vh', backgroundColor: '#f5f5f5' }}>
        <Box
          component="nav"
          sx={{
            width: 260,
            flexShrink: 0,
            borderRight: '1px solid',
            borderColor: 'divider',
            backgroundColor: '#fff',
            display: 'flex',
            flexDirection: 'column',
          }}
        >
          <Box sx={{ px: 3, py: 4, borderBottom: '1px solid', borderColor: 'divider' }}>
            <Typography variant="h6" sx={{ fontWeight: 700, color: '#1976d2' }}>
              Clinic Admin
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Centralized management console
            </Typography>
          </Box>
          <List sx={{ flexGrow: 1, py: 1 }}>
            {ADMIN_SIDEBAR_ITEMS.map((item) => (
              <ListItemButton
                key={item.id}
                selected={activeSection === item.id}
                disabled={item.disabled}
                onClick={() => {
                  if (!item.disabled) {
                    handleSectionSelect(item.id);
                  }
                }}
              >
                <ListItemText
                  primary={item.label}
                  primaryTypographyProps={{
                    fontWeight: activeSection === item.id ? 600 : 400,
                  }}
                />
              </ListItemButton>
            ))}
          </List>
          <Divider />
          <Box sx={{ px: 3, py: 2 }}>
            <Typography variant="caption" color="text.secondary">
              Tip: Keep doctor profiles and appointments accurate to ensure smooth scheduling.
            </Typography>
          </Box>
        </Box>

        <Box component="main" sx={{ flexGrow: 1 }}>
          {renderMainContent()}
        </Box>
      </Box>

      <Dialog open={Boolean(selectedDoctor)} onClose={handleDoctorDialogClose} maxWidth="sm" fullWidth>
        <DialogTitle>Edit Doctor Profile</DialogTitle>
        <DialogContent dividers>
          <Box sx={{ display: 'grid', gap: 2, pt: 1 }}>
            <TextField
              label="Name"
              value={formState.name}
              onChange={handleDoctorFieldChange('name')}
              fullWidth
              required
            />
            <TextField
              label="Email"
              type="email"
              value={formState.email}
              onChange={handleDoctorFieldChange('email')}
              fullWidth
              required
            />
            <TextField
              label="Phone"
              value={formState.phone}
              onChange={handleDoctorFieldChange('phone')}
              fullWidth
              required
            />
            <FormControl size="small">
              <InputLabel id="doctor-gender-select">Gender</InputLabel>
              <Select
                labelId="doctor-gender-select"
                label="Gender"
                value={formState.gender}
                onChange={handleDoctorFieldChange('gender')}
              >
                <MenuItem value="">Not specified</MenuItem>
                <MenuItem value="Male">Male</MenuItem>
                <MenuItem value="Female">Female</MenuItem>
              </Select>
            </FormControl>
            <FormControl size="small">
              <InputLabel id="doctor-role-select">Role</InputLabel>
              <Select
                labelId="doctor-role-select"
                label="Role"
                value={formState.role}
                onChange={handleDoctorFieldChange('role')}
              >
                <MenuItem value="Doctor">Doctor</MenuItem>
                <MenuItem value="Patient">Patient</MenuItem>
                <MenuItem value="Admin">Admin</MenuItem>
              </Select>
            </FormControl>
            <TextField
              label="Experience"
              value={formState.experience}
              onChange={handleDoctorFieldChange('experience')}
              placeholder="e.g. 10 years"
              fullWidth
            />
            <TextField
              label="Specialty ID"
              value={formState.specialtyId}
              onChange={handleDoctorFieldChange('specialtyId')}
              helperText={selectedDoctor?.specialty?.name ? `Current: ${selectedDoctor.specialty.name}` : 'Leave blank to unset'}
              fullWidth
            />
          </Box>
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={handleDoctorDialogClose} disabled={doctorSaving}>
            Cancel
          </Button>
          <Button variant="contained" onClick={handleDoctorSubmit} disabled={doctorSaving}>
            {doctorSaving ? 'Saving...' : 'Save Changes'}
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog open={Boolean(selectedAppointment)} onClose={handleAppointmentDialogClose} maxWidth="sm" fullWidth>
        <DialogTitle>Update Appointment</DialogTitle>
        <DialogContent dividers>
          {selectedAppointment && (
            <Box sx={{ mb: 2 }}>
              <Typography variant="subtitle2" sx={{ fontWeight: 600 }}>
                {selectedAppointment.patient?.name || 'Unnamed Patient'}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                {selectedAppointment.doctor?.name ? `Doctor: ${selectedAppointment.doctor.name}` : 'Doctor: Unassigned'}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Scheduled: {formatDateTime(selectedAppointment.startTime)}
              </Typography>
            </Box>
          )}
          <Box sx={{ display: 'grid', gap: 2 }}>
            <FormControl size="small">
              <InputLabel id="dialog-status-select">Status</InputLabel>
              <Select
                labelId="dialog-status-select"
                label="Status"
                value={appointmentForm.status}
                onChange={handleAppointmentFormChange('status')}
              >
                {APPOINTMENT_STATUS_OPTIONS.filter((option) => option.value !== 'all').map((option) => (
                  <MenuItem key={option.value} value={option.value}>
                    {option.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <FormControl size="small">
              <InputLabel id="dialog-billing-select">Billing Status</InputLabel>
              <Select
                labelId="dialog-billing-select"
                label="Billing Status"
                value={appointmentForm.billingStatus}
                onChange={handleAppointmentFormChange('billingStatus')}
              >
                {BILLING_STATUS_OPTIONS.filter((option) => option.value !== 'all').map((option) => (
                  <MenuItem key={option.value} value={option.value}>
                    {option.label}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>

            <TextField
              label="Fee"
              type="number"
              inputProps={{ min: 0, step: '0.01' }}
              value={appointmentForm.fee}
              onChange={handleAppointmentFormChange('fee')}
              size="small"
            />
            <TextField
              label="Currency"
              value={appointmentForm.currency}
              onChange={handleAppointmentFormChange('currency')}
              size="small"
              inputProps={{ maxLength: 3 }}
            />
            <TextField
              label="Paid at"
              type="datetime-local"
              value={appointmentForm.paidAt}
              onChange={handleAppointmentFormChange('paidAt')}
              InputLabelProps={{ shrink: true }}
              size="small"
            />
          </Box>
        </DialogContent>
        <DialogActions sx={{ px: 3, py: 2 }}>
          <Button onClick={handleAppointmentDialogClose} disabled={appointmentSaving}>
            Cancel
          </Button>
          <Button variant="contained" onClick={handleAppointmentSubmit} disabled={appointmentSaving}>
            {appointmentSaving ? 'Saving...' : 'Save Changes'}
          </Button>
        </DialogActions>
      </Dialog>
    </>
  );
};

export default AdminPanel;
