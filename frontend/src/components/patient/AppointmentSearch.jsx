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
  Typography,
  Button,
  Chip,
} from '@mui/material';
import { format } from 'date-fns';
import { useDebounce } from '../../hooks/useDebounce';
import { appointmentsService } from '../../services/appointments';

const AppointmentSearch = ({ onSelectSlot }) => {
  const [filters, setFilters] = useState({
    specialty: '',
    clinic: '',
    date: null,
    doctorName: '',
  });
  const [availableSlots, setAvailableSlots] = useState([]);
  const [loading, setLoading] = useState(false);

  const debouncedFilters = useDebounce(filters, 500);

  useEffect(() => {
    const searchSlots = async () => {
      const { date, specialty, clinic, doctorName } = debouncedFilters;

      if (!date && !specialty && !clinic && !doctorName) {
        setAvailableSlots([]);
        setLoading(false);
        return;
      }

      setLoading(true);
      try {
        const response = await appointmentsService.searchAvailableSlots({
          specialty,
          clinic,
          doctorName,
          date: date ? format(date, 'yyyy-MM-dd') : undefined,
        });
        setAvailableSlots(response.data || []);
      } catch (error) {
        console.error('Error fetching slots:', error);
        setAvailableSlots([]);
      } finally {
        setLoading(false);
      }
    };

    searchSlots();
  }, [debouncedFilters]);

  const handleFilterChange = (field, value) => {
    setFilters((prev) => ({ ...prev, [field]: value }));
  };

  const handleSlotSelect = (slot) => {
    onSelectSlot?.(slot);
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
          {loading ? (
            <Grid item xs={12}>
              <Typography align="center">Loading available slots...</Typography>
            </Grid>
          ) : availableSlots.length > 0 ? (
            availableSlots.map((slot) => (
              <Grid item xs={12} md={6} lg={4} key={slot.id || `${slot.doctorName}-${slot.datetime}`}>
                <Card>
                  <CardContent>
                    <Typography variant="h6">Dr. {slot.doctorName || 'Unknown'}</Typography>
                    <Typography color="textSecondary" gutterBottom>
                      {slot.specialty || 'General'}
                    </Typography>
                    <Typography variant="body2" gutterBottom>
                      {slot.clinic || 'Clinic'} {slot.address ? `- ${slot.address}` : ''}
                    </Typography>
                    <Box sx={{ mt: 2, mb: 2 }}>
                      <Chip
                        label={slot.datetime ? format(new Date(slot.datetime), 'MMM dd, yyyy') : 'Date TBD'}
                        color="primary"
                        size="small"
                        sx={{ mr: 1 }}
                      />
                      {slot.datetime && (
                        <Chip
                          label={format(new Date(slot.datetime), 'h:mm a')}
                          color="secondary"
                          size="small"
                        />
                      )}
                    </Box>
                    <Button fullWidth variant="contained" onClick={() => handleSlotSelect(slot)}>
                      Book This Slot
                    </Button>
                  </CardContent>
                </Card>
              </Grid>
            ))
          ) : (
            <Grid item xs={12}>
              <Typography align="center" color="textSecondary">
                No available slots found. Try adjusting your search criteria.
              </Typography>
            </Grid>
          )}
        </Grid>
      </Box>
    </LocalizationProvider>
  );
};

export default AppointmentSearch;
