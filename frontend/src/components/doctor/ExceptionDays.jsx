import React, { useState } from 'react';
import { Box, Typography, TextField, Button, List, ListItem, ListItemText, Alert } from '@mui/material';

const ExceptionDays = () => {
  const [exceptions, setExceptions] = useState([]);
  const [form, setForm] = useState({ date: '', reason: '' });
  const [message, setMessage] = useState(null);

  const handleSubmit = (event) => {
    event.preventDefault();
    if (!form.date || !form.reason) {
      setMessage({ type: 'error', text: 'Please supply a date and reason' });
      return;
    }

    setExceptions((prev) => [...prev, { ...form, id: Date.now() }]);
    setForm({ date: '', reason: '' });
    setMessage({ type: 'success', text: 'Exception stored locally (API not yet implemented)' });
  };

  return (
    <Box component="section" sx={{ mt: 4 }}>
      <Typography variant="h6" gutterBottom>
        Exception Days
      </Typography>
      {message && (
        <Alert severity={message.type} sx={{ mb: 2 }}>
          {message.text}
        </Alert>
      )}
      <Box component="form" onSubmit={handleSubmit} sx={{ display: 'flex', gap: 2, flexWrap: 'wrap' }}>
        <TextField
          type="date"
          label="Date"
          InputLabelProps={{ shrink: true }}
          value={form.date}
          onChange={(e) => setForm((prev) => ({ ...prev, date: e.target.value }))}
        />
        <TextField
          label="Reason"
          value={form.reason}
          onChange={(e) => setForm((prev) => ({ ...prev, reason: e.target.value }))}
          sx={{ flex: 1, minWidth: 200 }}
        />
        <Button type="submit" variant="outlined">
          Add
        </Button>
      </Box>

      <List dense sx={{ mt: 3 }}>
        {exceptions.map((item) => (
          <ListItem key={item.id} divider>
            <ListItemText primary={item.date} secondary={item.reason} />
          </ListItem>
        ))}
        {exceptions.length === 0 && (
          <Typography variant="body2" color="text.secondary">
            No exception days configured.
          </Typography>
        )}
      </List>
    </Box>
  );
};

export default ExceptionDays;
