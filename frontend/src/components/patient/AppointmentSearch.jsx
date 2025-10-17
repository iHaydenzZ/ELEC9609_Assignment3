import React, { useState, useEffect } from 'react';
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
import { format } from 'date-fns';
import { useDebounce } from '../../hooks/useDebounce';
import { appointmentsService } from '../../services/appointments';

const AppointmentSearch = ({ onSelectSlot, selectedDate, onDateChange }) => {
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

  const debouncedFilters = useDebounce(filters, 500);

  useEffect(() => {
    setFilters((prev) => ({
      ...prev,
      date: selectedDate ?? null,
    }));
  }, [selectedDate]);

  useEffect(() => {
    const searchSlots = async () => {
      const { date, specialty, clinic, doctorName } = debouncedFilters;

      if (!date) {
        setDoctorSummaries([]);
        setFeedbackMessage('Select a date to view available doctors.');
        setLoadingSummaries(false);
        return;
      }

      setLoadingSummaries(true);
      try {
        const params = {
          date: format(date, 'yyyy-MM-dd'),
        };
        if (specialty) params.specialty = specialty;
        if (clinic) params.clinic = clinic;
        if (doctorName) params.doctor_name = doctorName;

        const response = await appointmentsService.searchAvailableSlots({
          ...params,
        });
        const summaries = response.data || [];
        setDoctorSummaries(summaries);
        if (summaries.length === 0) {
          setFeedbackMessage('No available doctors found for the selected date.');
        } else {
          setFeedbackMessage('');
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
  }, [debouncedFilters]);

  const handleFilterChange = (field, value) => {
    setFilters((prev) => ({ ...prev, [field]: value }));
    if (field === 'date') {
      onDateChange?.(value);
      if (!value) {
        setExpandedDoctorId(null);
        setDoctorSlots({});
      }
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
    if (doctorSlots[doctorId]) {
      return;
    }

    setLoadingSlots((prev) => ({ ...prev, [doctorId]: true }));
    try {
      const response = await appointmentsService.getDoctorSlots({
        doctorId,
        date: format(filters.date, 'yyyy-MM-dd'),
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
                <MenuItem value="">All</MenuItem>
                <MenuItem value="general">General Dentistry</MenuItem>
                <MenuItem value="orthodontics">Orthodontics</MenuItem>
                <MenuItem value="pediatric">Pediatric Dentistry</MenuItem>
                <MenuItem value="oral_surgery">Oral Surgery</MenuItem>
                <MenuItem value="endodontics">Endodontics</MenuItem>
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
                <MenuItem value="">All</MenuItem>
                <MenuItem value="main">Main Clinic</MenuItem>
                <MenuItem value="north">North Branch</MenuItem>
                <MenuItem value="south">South Branch</MenuItem>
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

              return (
                <Grid item xs={12} md={6} key={doctor.doctorId}>
                  <Card>
                    <CardContent>
                      <Typography variant="h6" gutterBottom>
                        {doctor.doctorName || 'Doctor'}
                      </Typography>
                      <Typography color="textSecondary" gutterBottom>
                        {doctor.specialty || 'General Practice'}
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
                              const start = slot.datetime ? new Date(slot.datetime) : null;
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
                                      {start ? format(start, 'MMM dd, yyyy · h:mm a') : 'Time TBD'}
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
