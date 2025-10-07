import React, { useState } from 'react';
import {
  Box,
  Typography,
  TextField,
  Button,
  Grid,
  Alert,
  List,
  ListItem,
  ListItemText,
} from '@mui/material';
import { format } from 'date-fns';

const AvailabilityEditor = () => {
  const [availability, setAvailability] = useState([]);
  const [form, setForm] = useState({ date: '', start: '', end: '' });
  const [message, setMessage] = useState(null);

  const handleChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleAdd = (event) => {
    event.preventDefault();
    if (!form.date || !form.start || !form.end) {
      setMessage({ type: 'error', text: 'Please complete all fields' });
      return;
    }

    setAvailability((prev) => [...prev, { ...form, id: Date.now() }]);
    setForm({ date: '', start: '', end: '' });
    setMessage({ type: 'success', text: 'Availability saved locally (API not yet implemented)' });
  };

  return (
    <Box component="section" sx={{ mt: 4 }}>
      <Typography variant="h6" gutterBottom>
        Manage Availability
      </Typography>
      {message && (
        <Alert severity={message.type} sx={{ mb: 2 }}>
          {message.text}
        </Alert>
      )}
      <Box component="form" onSubmit={handleAdd}>
        <Grid container spacing={2}>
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
        <Button type="submit" variant="contained" sx={{ mt: 2 }}>
          Add Availability
        </Button>
      </Box>

      <List dense sx={{ mt: 3 }}>
        {availability.map((slot) => (
          <ListItem key={slot.id} divider>
            <ListItemText
              primary={format(new Date(slot.date), 'dd MMM yyyy')}
              secondary={`${slot.start} - ${slot.end}`}
            />
          </ListItem>
        ))}
        {availability.length === 0 && (
          <Typography variant="body2" color="text.secondary">
            No availability added yet.
          </Typography>
        )}
      </List>
    </Box>
  );
};

export default AvailabilityEditor;
