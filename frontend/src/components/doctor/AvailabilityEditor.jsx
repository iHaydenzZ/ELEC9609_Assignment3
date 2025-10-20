import React, { useState, useEffect } from 'react';
import {
  Box,
  TextField,
  Button,
  Grid,
  Alert,
  CircularProgress,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
} from '@mui/material';
import api from '../../services/api';

const AvailabilityEditor = () => {
  const [form, setForm] = useState({ date: '', start: '', end: '', clinicId: '' });
  const [message, setMessage] = useState(null);
  const [loading, setLoading] = useState(false);
  const [clinics, setClinics] = useState([]);
  const [loadingClinics, setLoadingClinics] = useState(true);

  useEffect(() => {
    const fetchClinics = async () => {
      try {
        const response = await api.get('/clinics');
        if (response.data.ok) {
          setClinics(response.data.data || []);
        }
      } catch (error) {
        console.error('Error fetching clinics:', error);
      } finally {
        setLoadingClinics(false);
      }
    };

    fetchClinics();
  }, []);

  const handleChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleAdd = async (event) => {
    event.preventDefault();
    if (!form.date || !form.start || !form.end || !form.clinicId) {
      setMessage({ type: 'error', text: 'Please complete all fields including clinic selection' });
      return;
    }

    setLoading(true);
    setMessage(null);

    try {
      const response = await api.post('/availability', {
        date: form.date,
        start: form.start,
        end: form.end,
        clinic_id: form.clinicId,
      });

      if (response.data.ok) {
        setForm({ date: '', start: '', end: '', clinicId: '' });
        setMessage({ type: 'success', text: 'Availability slot created successfully!' });
      } else {
        setMessage({
          type: 'error',
          text: response.data.error?.message || 'Failed to create availability'
        });
      }
    } catch (error) {
      console.error('Error creating availability:', error);
      const errorMessage = error.response?.data?.error?.message ||
                          error.message ||
                          'Failed to create availability slot';
      setMessage({ type: 'error', text: errorMessage });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box component="section">
      {message && (
        <Alert severity={message.type} sx={{ mb: 2 }}>
          {message.text}
        </Alert>
      )}
      <Box component="form" onSubmit={handleAdd}>
        <Grid container spacing={2}>
          <Grid item xs={12}>
            <FormControl fullWidth disabled={loadingClinics}>
              <InputLabel>Clinic</InputLabel>
              <Select
                value={form.clinicId}
                onChange={(e) => handleChange('clinicId', e.target.value)}
                label="Clinic"
              >
                {clinics.map((clinic) => (
                  <MenuItem key={clinic.id} value={clinic.id}>
                    {clinic.name}
                  </MenuItem>
                ))}
              </Select>
            </FormControl>
          </Grid>
          <Grid item xs={12} md={4}>
            <TextField
              type="date"
              label="Date"
              InputLabelProps={{ shrink: true }}
              value={form.date}
              onChange={(e) => handleChange('date', e.target.value)}
              fullWidth
            />
          </Grid>
          <Grid item xs={12} md={4}>
            <TextField
              type="time"
              label="Start"
              InputLabelProps={{ shrink: true }}
              value={form.start}
              onChange={(e) => handleChange('start', e.target.value)}
              fullWidth
            />
          </Grid>
          <Grid item xs={12} md={4}>
            <TextField
              type="time"
              label="End"
              InputLabelProps={{ shrink: true }}
              value={form.end}
              onChange={(e) => handleChange('end', e.target.value)}
              fullWidth
            />
          </Grid>
        </Grid>
        <Button
          type="submit"
          variant="contained"
          sx={{ mt: 2 }}
          disabled={loading}
          fullWidth
        >
          {loading ? <CircularProgress size={24} /> : 'Add Availability'}
        </Button>
      </Box>
    </Box>
  );
};

export default AvailabilityEditor;
