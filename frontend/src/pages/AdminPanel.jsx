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
  FormControlLabel,
  InputLabel,
  List,
  ListItemButton,
  ListItemText,
  MenuItem,
  Paper,
  Select,
  Stack,
  Switch,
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

const DOCTOR_SIDEBAR_ITEMS = [
  { id: 'overview', label: 'Dashboard Overview', disabled: true },
  { id: 'doctors', label: 'Doctor Profiles', disabled: false },
  { id: 'appointments', label: 'Appointment Management', disabled: false },
  { id: 'analytics', label: 'Analytics', disabled: true },
  { id: 'settings', label: 'System Settings', disabled: true },
];

const APPOINTMENT_STATUS_OPTIONS = [
  { value: 'all', label: 'All statuses' },
  { value: 'scheduled', label: 'Scheduled' },
  { value: 'completed', label: 'Completed' },
  { value: 'canceled', label: 'Canceled' },
  { value: 'no_show', label: 'No Show' },
];

const BILLING_STATUS_OPTIONS = [
  { value: 'all', label: 'All billing statuses' },
  { value: 'paid', label: 'Paid' },
  { value: 'unpaid', label: 'Unpaid' },
];

const statusColorMap = {
  scheduled: 'info',
  completed: 'success',
  canceled: 'default',
  no_show: 'warning',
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

const formatCurrency = (cents, currency = 'AUD') => {
  const amount = (Number(cents) || 0) / 100;
  try {
    return new Intl.NumberFormat(undefined, { style: 'currency', currency }).format(amount);
  } catch {
    return `${currency} ${amount.toFixed(2)}`;
  }
};

const buildInitialFormState = () => ({
  firstName: '',
  lastName: '',
  email: '',
  title: '',
  licenseNo: '',
  yearsExperience: '',
  bio: '',
  isActive: true,
});

const buildAppointmentFormState = (appointment) => ({
  status: appointment?.status || 'scheduled',
  billingStatus: appointment?.billingStatus || 'unpaid',
  feeCents:
    typeof appointment?.feeCents === 'number' && !Number.isNaN(appointment.feeCents)
      ? String(appointment.feeCents)
      : '',
  paidAt: toDateTimeLocal(appointment?.paidAt),
  externalRef: appointment?.externalRef || '',
});

const AdminPanel = () => {
  const [activeSection, setActiveSection] = useState('doctors');
  const [doctors, setDoctors] = useState([]);
  const [doctorsLoading, setDoctorsLoading] = useState(true);
  const [selectedDoctor, setSelectedDoctor] = useState(null);
  const [formState, setFormState] = useState(buildInitialFormState);
  const [doctorSaving, setDoctorSaving] = useState(false);
  const [appointments, setAppointments] = useState([]);
  const [appointmentsLoading, setAppointmentsLoading] = useState(false);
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
    if (activeSection === 'appointments') {
      loadAppointments(appointmentFilters);
    }
  }, [activeSection, appointmentFilters, loadAppointments]);

  const handleDoctorEdit = (doctor) => {
    setSelectedDoctor(doctor);
    setFormState({
      firstName: doctor.firstName || '',
      lastName: doctor.lastName || '',
      email: doctor.email || '',
      title: doctor.title || '',
      licenseNo: doctor.licenseNo || '',
      yearsExperience: typeof doctor.yearsExperience === 'number' ? String(doctor.yearsExperience) : '',
      bio: doctor.bio || '',
      isActive: Boolean(doctor.isActive),
    });
  };

  const handleDoctorDialogClose = () => {
    setSelectedDoctor(null);
    setFormState(buildInitialFormState());
  };

  const handleDoctorFieldChange = (field) => (event) => {
    setFormState((prev) => ({
      ...prev,
      [field]: event.target.value,
    }));
  };

  const handleDoctorToggleActive = (event) => {
    setFormState((prev) => ({
      ...prev,
      isActive: event.target.checked,
    }));
  };

  const handleDoctorSubmit = async () => {
    if (!selectedDoctor) {
      return;
    }

    const yearsValue = formState.yearsExperience === '' ? null : Number(formState.yearsExperience);
    if (yearsValue !== null && (Number.isNaN(yearsValue) || yearsValue < 0)) {
      toast.error('Years of experience must be a non-negative number');
      return;
    }

    setDoctorSaving(true);
    try {
      const payload = {
        firstName: formState.firstName.trim(),
        lastName: formState.lastName.trim(),
        email: formState.email.trim(),
        title: formState.title.trim(),
        licenseNo: formState.licenseNo.trim(),
        bio: formState.bio.trim(),
        yearsExperience: yearsValue,
        isActive: formState.isActive,
      };

      if (!payload.email) {
        toast.error('Email is required');
        setDoctorSaving(false);
        return;
      }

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

    if (appointmentForm.status !== selectedAppointment.status) {
      payload.status = appointmentForm.status;
    }

    if (appointmentForm.billingStatus !== selectedAppointment.billingStatus) {
      payload.billingStatus = appointmentForm.billingStatus;
    }

    const initialFee =
      typeof selectedAppointment.feeCents === 'number' && !Number.isNaN(selectedAppointment.feeCents)
        ? String(selectedAppointment.feeCents)
        : '';
    if (appointmentForm.feeCents !== initialFee) {
      if (appointmentForm.feeCents === '') {
        payload.feeCents = null;
      } else {
        const parsedFee = Number(appointmentForm.feeCents);
        if (!Number.isFinite(parsedFee) || !Number.isInteger(parsedFee)) {
          toast.error('Fee must be a whole number of cents');
          return;
        }
        if (parsedFee < 0) {
          toast.error('Fee cannot be negative');
          return;
        }
        payload.feeCents = parsedFee;
      }
    }

    const normalizedExternalRef = appointmentForm.externalRef.trim();
    const initialExternalRef = selectedAppointment.externalRef || '';
    if (normalizedExternalRef !== initialExternalRef) {
      payload.externalRef = normalizedExternalRef || null;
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
  };

  const renderDoctorName = (doctor) => {
    if (doctor.fullName) {
      return doctor.fullName;
    }
    const combined = [doctor.firstName, doctor.lastName].filter(Boolean).join(' ');
    return combined || 'Unnamed Doctor';
  };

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
        Review and update the credentials and activation status for each doctor.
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
                  <TableCell>Title</TableCell>
                  <TableCell>License</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell align="right">Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {doctors.map((doctor) => (
                  <TableRow key={doctor.id} hover>
                    {/*这里是组装Doctor的名字*/}
                    <TableCell sx={{ minWidth: 180 }}>{renderDoctorName(doctor)}</TableCell>
                    <TableCell sx={{ minWidth: 200 }}>{doctor.email}</TableCell>
                    <TableCell>{doctor.title || 'N/A'}</TableCell>
                    <TableCell>{doctor.licenseNo || 'N/A'}</TableCell>
                    <TableCell>
                      <Chip
                        label={doctor.isActive ? 'Active' : 'Inactive'}
                        color={doctor.isActive ? 'success' : 'default'}
                        size="small"
                      />
                    </TableCell>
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
                    <TableCell>{formatCurrency(appointment.feeCents, appointment.currency)}</TableCell>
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
    if (activeSection === 'doctors') {
      return renderDoctorsSection();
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
            {DOCTOR_SIDEBAR_ITEMS.map((item) => (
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
              label="First Name"
              value={formState.firstName}
              onChange={handleDoctorFieldChange('firstName')}
              fullWidth
            />
            <TextField
              label="Last Name"
              value={formState.lastName}
              onChange={handleDoctorFieldChange('lastName')}
              fullWidth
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
              label="Title"
              value={formState.title}
              onChange={handleDoctorFieldChange('title')}
              fullWidth
            />
            <TextField
              label="License Number"
              value={formState.licenseNo}
              onChange={handleDoctorFieldChange('licenseNo')}
              fullWidth
            />
            <TextField
              label="Years of Experience"
              type="number"
              inputProps={{ min: 0 }}
              value={formState.yearsExperience}
              onChange={handleDoctorFieldChange('yearsExperience')}
              fullWidth
            />
            <TextField
              label="Bio"
              value={formState.bio}
              onChange={handleDoctorFieldChange('bio')}
              multiline
              minRows={3}
              fullWidth
            />
            <FormControlLabel
              control={<Switch checked={formState.isActive} onChange={handleDoctorToggleActive} />}
              label="Active"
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
              label="Fee (cents)"
              type="number"
              inputProps={{ min: 0, step: 1 }}
              value={appointmentForm.feeCents}
              onChange={handleAppointmentFormChange('feeCents')}
              size="small"
            />
            <TextField
              label="Paid at"
              type="datetime-local"
              value={appointmentForm.paidAt}
              onChange={handleAppointmentFormChange('paidAt')}
              InputLabelProps={{ shrink: true }}
              size="small"
            />
            <TextField
              label="External reference"
              value={appointmentForm.externalRef}
              onChange={handleAppointmentFormChange('externalRef')}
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
