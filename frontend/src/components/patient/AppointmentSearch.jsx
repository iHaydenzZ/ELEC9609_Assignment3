import React, { useState, useEffect, useCallback, useRef } from 'react';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { AdapterDateFns } from '@mui/x-date-pickers/AdapterDateFns';
import {
  Box,
  TextField,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Grid,
  Card,
  CardContent,
  CardActions,
  Typography,
  Button,
  Chip,
  CircularProgress,
  Divider,
  Stack,
  Alert,
} from '@mui/material';
import { format, parseISO } from 'date-fns';
import { useDebounce } from '../../hooks/useDebounce';
import { appointmentsService } from '../../services/appointments';

const normalizeSpecialtyOptions = (items = []) => (
  items
    .map((item) => {
      if (!item) return null;
      if (typeof item === 'string') {
        return { id: null, name: item };
      }
      return {
        id: item.id ?? item.specialtyId ?? null,
        name: item.name || '',
        description: item.description ?? null,
        fee: item.fee ?? null,
      };
    })
    .filter((option) => option && option.name)
);

const normalizeClinicOptions = (items = []) => (
  items
    .map((item) => {
      if (!item) return null;
      return {
        id: item.id ?? item.clinicId ?? null,
        name: item.name || item.clinic || '',
        address: item.address ?? item.clinicAddress ?? '',
        phone: item.phone ?? null,
      };
    })
    .filter((option) => option && option.name)
);

const mergeOptionLists = (existing = [], incoming = []) => {
  if (!Array.isArray(existing)) existing = [];
  if (!Array.isArray(incoming)) incoming = [];
  const map = new Map();
  existing.forEach((option) => {
    if (!option) return;
    const key = option.id != null
      ? `id-${option.id}`
      : `name-${(option.name || '').toLowerCase()}`;
    map.set(key, option);
  });
  incoming.forEach((option) => {
    if (!option) return;
    const key = option.id != null
      ? `id-${option.id}`
      : `name-${(option.name || '').toLowerCase()}`;
    const previous = map.get(key) || {};
    map.set(key, { ...previous, ...option });
  });
  return Array.from(map.values()).sort((a, b) =>
    (a.name || '').localeCompare(b.name || '', undefined, { sensitivity: 'base' })
  );
};

const optionsEqual = (left = [], right = []) => {
  if (!Array.isArray(left) || !Array.isArray(right)) return false;
  if (left.length !== right.length) return false;
  for (let idx = 0; idx < left.length; idx += 1) {
    const a = left[idx] || {};
    const b = right[idx] || {};
    if ((a.id ?? null) !== (b.id ?? null)) return false;
    if ((a.name ?? '') !== (b.name ?? '')) return false;
    if ((a.description ?? null) !== (b.description ?? null)) return false;
    if ((a.fee ?? null) !== (b.fee ?? null)) return false;
    if ((a.address ?? null) !== (b.address ?? null)) return false;
    if ((a.phone ?? null) !== (b.phone ?? null)) return false;
  }
  return true;
};

const AppointmentSearch = ({ onSelectSlot, selectedDate, onDateChange, refreshKey = 0 }) => {
  const [filters, setFilters] = useState({
    specialty: '',
    clinic: '',
    date: selectedDate ?? null,
    doctorName: '',
  });
  const [doctorSummaries, setDoctorSummaries] = useState([]);
  const [loadingSummaries, setLoadingSummaries] = useState(false);
  const [expandedDoctorId, setExpandedDoctorId] = useState(null);
  const [doctorSlots, setDoctorSlots] = useState({});
  const [loadingSlots, setLoadingSlots] = useState({});
  const [feedbackMessage, setFeedbackMessage] = useState('');
  const [specialtyOptions, setSpecialtyOptions] = useState([]);
  const [clinicOptions, setClinicOptions] = useState([]);

  const debouncedFilters = useDebounce(filters, 500);
  const doctorSlotsRef = useRef(doctorSlots);

  useEffect(() => {
    doctorSlotsRef.current = doctorSlots;
  }, [doctorSlots]);

  const specialtyOptionsRef = useRef(specialtyOptions);
  const clinicOptionsRef = useRef(clinicOptions);

  useEffect(() => {
    specialtyOptionsRef.current = specialtyOptions;
  }, [specialtyOptions]);

  useEffect(() => {
    clinicOptionsRef.current = clinicOptions;
  }, [clinicOptions]);
  useEffect(() => {
    setFilters((prev) => ({
      ...prev,
      date: selectedDate ?? null,
    }));
  }, [selectedDate]);

  const updateSpecialtyOptions = useCallback((normalizedOptions) => {
    if (!Array.isArray(normalizedOptions) || normalizedOptions.length === 0) {
      return;
    }
    setSpecialtyOptions((prev) => {
      const merged = mergeOptionLists(prev, normalizedOptions);
      return optionsEqual(prev, merged) ? prev : merged;
    });
  }, []);

  const updateClinicOptions = useCallback((normalizedOptions) => {
    if (!Array.isArray(normalizedOptions) || normalizedOptions.length === 0) {
      return;
    }
    setClinicOptions((prev) => {
      const merged = mergeOptionLists(prev, normalizedOptions);
      return optionsEqual(prev, merged) ? prev : merged;
    });
  }, []);

  useEffect(() => {
    const loadReferenceData = async () => {
      try {
        const [specialtiesRes, clinicsRes] = await Promise.all([
          appointmentsService.listSpecialties().catch(() => null),
          appointmentsService.listClinics({ include_meta: '1' }).catch(() => null),
        ]);

        const baseSpecialties = normalizeSpecialtyOptions(specialtiesRes?.data || []);
        const baseClinics = normalizeClinicOptions(clinicsRes?.data || []);

        updateSpecialtyOptions(baseSpecialties);
        updateClinicOptions(baseClinics);
      } catch (error) {
        console.error('Error loading reference data', error);
      }
    };

    loadReferenceData();
  }, [updateSpecialtyOptions, updateClinicOptions]);

  const fetchDoctorSlots = useCallback(async (doctorId, { force = false } = {}) => {
    if (!filters.date) {
      return;
    }
    if (!force && doctorSlotsRef.current[doctorId]) {
      return;
    }

    setLoadingSlots((prev) => ({ ...prev, [doctorId]: true }));
    try {
      const response = await appointmentsService.getDoctorSlots({
        doctorId,
        date: format(filters.date, 'yyyy-MM-dd'),
        clinic: filters.clinic,
      });
      setDoctorSlots((prev) => ({
        ...prev,
        [doctorId]: response.data || [],
      }));
    } catch (error) {
      console.error('Error fetching doctor slots:', error);
      setDoctorSlots((prev) => ({
        ...prev,
        [doctorId]: [],
      }));
    } finally {
      setLoadingSlots((prev) => ({ ...prev, [doctorId]: false }));
    }
  }, [filters.date, filters.clinic]);

  useEffect(() => {
    const searchSlots = async () => {
      const { date, specialty, clinic, doctorName } = debouncedFilters;

      if (!date) {
        setDoctorSummaries([]);
        setDoctorSlots({});
        setExpandedDoctorId(null);
        setFeedbackMessage('Select a date to view available doctors.');
        setLoadingSummaries(false);
        return;
      }

      setLoadingSummaries(true);
      setFeedbackMessage('');

      try {
        const params = {
          date: format(date, 'yyyy-MM-dd'),
          include_clinic_meta: '1',
        };
        if (specialty) params.specialty = specialty;
        if (clinic) params.clinic = clinic;
        if (doctorName) params.doctor_name = doctorName;

        const response = await appointmentsService.searchAvailableSlots(params);
        const summaries = response.data || [];
        const meta = response.meta || {};
        const nextSpecialties = Array.isArray(meta.specialties) ? meta.specialties : [];
        const nextClinics = Array.isArray(meta.clinics) ? meta.clinics : [];

        setDoctorSummaries(summaries);

        const normalizedMetaSpecialties = normalizeSpecialtyOptions(nextSpecialties);
        const normalizedMetaClinics = normalizeClinicOptions(nextClinics);

        updateSpecialtyOptions(normalizedMetaSpecialties);
        updateClinicOptions(normalizedMetaClinics);

        if (summaries.length === 0) {
          setFeedbackMessage('No available doctors found for the selected date.');
        } else {
          setFeedbackMessage('');
        }

        setDoctorSlots((prev) => {
          if (!prev || Object.keys(prev).length === 0) {
            return prev;
          }
          const allowedIds = new Set(summaries.map((doctor) => String(doctor.doctorId)));
          const filteredEntries = Object.entries(prev).filter(([doctorId]) => allowedIds.has(String(doctorId)));
          if (filteredEntries.length === Object.keys(prev).length) {
            return prev;
          }
          return filteredEntries.reduce((acc, [doctorId, slots]) => {
            acc[doctorId] = slots;
            return acc;
          }, {});
        });

        setExpandedDoctorId((currentId) => {
          if (!currentId) {
            return currentId;
          }
          const stillVisible = summaries.some((doctor) => doctor.doctorId === currentId);
          return stillVisible ? currentId : null;
        });

        if (specialty) {
          const hasSpecialty = normalizedMetaSpecialties.some((option) => {
            const value = option.id != null ? String(option.id) : option.name || '';
            return value === specialty;
          }) || specialtyOptionsRef.current.some((option) => {
            const value = option.id != null ? String(option.id) : option.name || '';
            return value === specialty;
          });
          if (!hasSpecialty) {
            setFilters((prev) => (prev.specialty ? { ...prev, specialty: '' } : prev));
          }
        }

        if (clinic) {
          const hasClinic = normalizedMetaClinics.some((option) => {
            const value = option.id != null ? String(option.id) : option.name || '';
            return value === clinic;
          }) || clinicOptionsRef.current.some((option) => {
            const value = option.id != null ? String(option.id) : option.name || '';
            return value === clinic;
          });
          if (!hasClinic) {
            setFilters((prev) => (prev.clinic ? { ...prev, clinic: '' } : prev));
          }
        }
      } catch (error) {
        console.error('Error fetching doctor summaries:', error);
        setDoctorSummaries([]);
        setFeedbackMessage('Failed to load available doctors. Please try again later.');
      } finally {
        setLoadingSummaries(false);
      }
    };

    searchSlots();
  }, [debouncedFilters, refreshKey, updateSpecialtyOptions, updateClinicOptions]);

  useEffect(() => {
    if (!filters.date || !expandedDoctorId) {
      return;
    }
    fetchDoctorSlots(expandedDoctorId, { force: true });
  }, [refreshKey, expandedDoctorId, filters.date, fetchDoctorSlots]);

  const handleFilterChange = (field, value) => {
    setFilters((prev) => ({ ...prev, [field]: value }));
    if (field === 'date') {
      onDateChange?.(value);
      if (!value) {
        setExpandedDoctorId(null);
        setDoctorSlots({});
      }
    }
    if (field === 'specialty' || field === 'clinic') {
      setExpandedDoctorId(null);
      setDoctorSlots({});
    }
  };

  const handleSlotSelect = (slot) => {
    onSelectSlot?.(slot);
  };

  const handleToggleDoctor = async (doctorId) => {
    if (expandedDoctorId === doctorId) {
      setExpandedDoctorId(null);
      return;
    }

    if (!filters.date) {
      setFeedbackMessage('Select a date to view available doctors.');
      return;
    }

    setExpandedDoctorId(doctorId);
    await fetchDoctorSlots(doctorId);
  };

  return (
    <LocalizationProvider dateAdapter={AdapterDateFns}>
      <Box>
        <Grid container spacing={2} sx={{ mb: 3 }}>
          <Grid item xs={12} md={3}>
            <FormControl fullWidth>
              <InputLabel>Specialty</InputLabel>
              <Select
                value={filters.specialty}
                onChange={(e) => handleFilterChange('specialty', e.target.value)}
                label="Specialty"
              >
                <MenuItem value="">All specialties</MenuItem>
                {specialtyOptions.map((option) => {
                  const optionValue =
                    option.id != null ? String(option.id) : option.name || '';
                  if (!optionValue) {
                    return null;
                  }
                  return (
                    <MenuItem key={optionValue} value={optionValue}>
                      {option.name || 'Unknown specialty'}
                    </MenuItem>
                  );
                })}
              </Select>
            </FormControl>
          </Grid>

          <Grid item xs={12} md={3}>
            <FormControl fullWidth>
              <InputLabel>Clinic</InputLabel>
              <Select
                value={filters.clinic}
                onChange={(e) => handleFilterChange('clinic', e.target.value)}
                label="Clinic"
              >
                <MenuItem value="">All clinics</MenuItem>
                {clinicOptions.map((option) => {
                  const optionValue =
                    option.id != null ? String(option.id) : option.name || '';
                  if (!optionValue) {
                    return null;
                  }
                  return (
                    <MenuItem key={optionValue} value={optionValue}>
                      {option.name}
                      {option.address ? ` — ${option.address}` : ''}
                    </MenuItem>
                  );
                })}
              </Select>
            </FormControl>
          </Grid>

          <Grid item xs={12} md={3}>
            <DatePicker
              label="Select Date"
              value={filters.date}
              onChange={(newValue) => handleFilterChange('date', newValue)}
              slotProps={{ textField: { fullWidth: true } }}
              minDate={new Date()}
            />
          </Grid>

          <Grid item xs={12} md={3}>
            <TextField
              fullWidth
              label="Doctor Name"
              value={filters.doctorName}
              onChange={(e) => handleFilterChange('doctorName', e.target.value)}
            />
          </Grid>
        </Grid>

        <Grid container spacing={2}>
          {loadingSummaries ? (
            <Grid item xs={12}>
              <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
                <CircularProgress />
              </Box>
            </Grid>
          ) : doctorSummaries.length > 0 ? (
            doctorSummaries.map((doctor) => {
              const nextSlot = doctor.nextSlot ? new Date(doctor.nextSlot) : null;
              const convertedSlots = doctorSlots[doctor.doctorId] || [];
              const isExpanded = expandedDoctorId === doctor.doctorId;
              const isLoadingDoctorSlots = Boolean(loadingSlots[doctor.doctorId]);

              const specialtyNames = Array.isArray(doctor.specialties)
                ? doctor.specialties.map((spec) => spec?.name).filter(Boolean)
                : [];
              const specialtyLabel = specialtyNames.length
                ? specialtyNames.join(', ')
                : (doctor.specialty || 'General Practice');

              return (
                <Grid item xs={12} md={6} key={doctor.doctorId}>
                  <Card>
                    <CardContent>
                      <Typography variant="h6" gutterBottom>
                        {doctor.doctorName || 'Doctor'}
                      </Typography>
                      <Typography color="textSecondary" gutterBottom>
                        {specialtyLabel}
                      </Typography>
                      <Typography variant="body2" color="textSecondary" gutterBottom>
                        {doctor.doctorEmail || 'Email not available'}
                      </Typography>
                      <Typography variant="body2" gutterBottom>
                        {doctor.clinic || 'Clinic not specified'}
                        {doctor.address ? ` · ${doctor.address}` : ''}
                      </Typography>
                      <Box sx={{ display: 'flex', gap: 2, mt: 2 }}>
                        <Chip
                          label={`Remaining slots: ${doctor.remainingCount ?? 0}`}
                          color="primary"
                          size="small"
                        />
                        <Chip
                          label={nextSlot ? `Next slot: ${format(nextSlot, 'MMM dd, h:mm a')}` : 'Next slot: N/A'}
                          color="secondary"
                          size="small"
                        />
                      </Box>
                    </CardContent>
                    <CardActions sx={{ px: 2, pb: 2 }}>
                      <Button variant="outlined" fullWidth onClick={() => handleToggleDoctor(doctor.doctorId)}>
                        {isExpanded ? 'Hide Available Times' : 'View Available Times'}
                      </Button>
                    </CardActions>
                    {isExpanded && (
                      <Box sx={{ px: 2, pb: 2 }}>
                        <Divider sx={{ mb: 2 }} />
                        {isLoadingDoctorSlots ? (
                          <Box sx={{ display: 'flex', justifyContent: 'center', py: 2 }}>
                            <CircularProgress size={24} />
                          </Box>
                        ) : convertedSlots.length > 0 ? (
                          <Stack spacing={1}>
                            {convertedSlots.map((slot) => {
                              const startISO = slot.datetime || null;
                              const displayDateISO = slot.displayDate || startISO;
                              const start = startISO ? new Date(startISO) : null;
                              const displayDateValue = displayDateISO ? parseISO(displayDateISO) : null;
                              const displayDateLabel = displayDateValue ? format(displayDateValue, 'MMM dd, yyyy') : 'Date TBD';
                              const timeLabel = start ? format(start, 'h:mm a') : 'Time TBD';
                              return (
                                <Box
                                  key={slot.id || `${slot.doctorId}-${slot.datetime}`}
                                  sx={{
                                    display: 'flex',
                                    alignItems: 'center',
                                    justifyContent: 'space-between',
                                    border: '1px solid',
                                    borderColor: 'divider',
                                    borderRadius: 1,
                                    px: 2,
                                    py: 1,
                                  }}
                                >
                                  <Box>
                                    <Typography variant="subtitle2">
                                      {`${displayDateLabel} · ${timeLabel}`}
                                    </Typography>
                                    <Typography variant="caption" color="textSecondary">
                                      Duration: {slot.duration ?? 0} minutes
                                    </Typography>
                                  </Box>
                                  <Button variant="contained" size="small" onClick={() => handleSlotSelect(slot)}>
                                    Book
                                  </Button>
                                </Box>
                              );
                            })}
                          </Stack>
                        ) : (
                          <Typography variant="body2" color="textSecondary">
                            No available slots for this doctor on the selected date.
                          </Typography>
                        )}
                      </Box>
                    )}
                  </Card>
                </Grid>
              );
            })
          ) : (
            <Grid item xs={12}>
              {feedbackMessage ? (
                <Alert severity="info" sx={{ justifyContent: 'center' }}>
                  {feedbackMessage}
                </Alert>
              ) : (
                <Card>
                  <CardContent>
                    <Typography align="center" color="textSecondary">
                      No available doctors found. Try adjusting your search criteria.
                    </Typography>
                  </CardContent>
                </Card>
              )}
            </Grid>
          )}
        </Grid>
      </Box>
    </LocalizationProvider>
  );
};

export default AppointmentSearch;
