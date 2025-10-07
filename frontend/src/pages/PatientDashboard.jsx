import React, { useState } from 'react';
import { Container, Grid, Paper, Typography } from '@mui/material';
import AppointmentSearch from '../components/patient/AppointmentSearch';
import BookingCalendar from '../components/patient/BookingCalendar';
import AppointmentList from '../components/patient/AppointmentList';
import BookingConfirmation from '../components/patient/BookingConfirmation';
import { appointmentsService } from '../services/appointments';
import { toast } from 'react-toastify';

const PatientDashboard = () => {
  const [selectedSlot, setSelectedSlot] = useState(null);
  const [confirmationOpen, setConfirmationOpen] = useState(false);

  const handleSlotSelect = (slot) => {
    setSelectedSlot(slot);
    setConfirmationOpen(true);
  };

  const handleConfirmBooking = async () => {
    try {
      if (!selectedSlot) return;
      await appointmentsService.create({ availability: selectedSlot.id });
      toast.success('Appointment booked!');
    } catch (error) {
      toast.error(error.response?.data?.error?.message || 'Booking failed');
    } finally {
      setConfirmationOpen(false);
      setSelectedSlot(null);
    }
  };

  return (
    <Container maxWidth="lg" sx={{ py: 4 }}>
      <Typography variant="h4" gutterBottom>
        Patient Dashboard
      </Typography>
      <Grid container spacing={3}>
        <Grid item xs={12} md={8}>
          <Paper sx={{ p: 3 }}>
            <AppointmentSearch onSelectSlot={handleSlotSelect} />
          </Paper>
        </Grid>
        <Grid item xs={12} md={4}>
          <Paper sx={{ p: 3, mb: 3 }}>
            <BookingCalendar />
          </Paper>
          <Paper sx={{ p: 3 }}>
            <Typography variant="h6" gutterBottom>
              Upcoming Appointments
            </Typography>
            <AppointmentList />
          </Paper>
        </Grid>
      </Grid>

      <BookingConfirmation
        open={confirmationOpen}
        slot={selectedSlot}
        onConfirm={handleConfirmBooking}
        onCancel={() => setConfirmationOpen(false)}
      />
    </Container>
  );
};

export default PatientDashboard;
