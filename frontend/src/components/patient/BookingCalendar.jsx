import React, { useState, useEffect } from 'react';
import Calendar from 'react-calendar';
import 'react-calendar/dist/Calendar.css';
import { Box, Typography } from '@mui/material';

const BookingCalendar = ({ value, onDateChange }) => {
  const [selectedDate, setSelectedDate] = useState(value ?? new Date());

  useEffect(() => {
    if (!value) {
      return;
    }
    const current = selectedDate ? selectedDate.getTime() : null;
    const incoming = value.getTime();
    if (current !== incoming) {
      setSelectedDate(value);
    }
  }, [value]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleChange = (date) => {
    setSelectedDate(date);
    onDateChange?.(date);
  };

  return (
    <Box sx={{ '& .react-calendar': { width: '100%', border: 'none', backgroundColor: '#fff', borderRadius: 2, boxShadow: 1 } }}>
      <Typography variant="h6" gutterBottom>
        Select Appointment Date
      </Typography>
      <Calendar onChange={handleChange} value={selectedDate} minDate={new Date()} />
    </Box>
  );
};

export default BookingCalendar;
