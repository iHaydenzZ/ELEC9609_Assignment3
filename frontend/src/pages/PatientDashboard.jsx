import React, { useState } from 'react';
import { Container, Grid, Paper, Typography, Box, Divider } from '@mui/material';
import AppointmentSearch from '../components/patient/AppointmentSearch';
import BookingCalendar from '../components/patient/BookingCalendar';
import AppointmentList from '../components/patient/AppointmentList';
import BookingConfirmation from '../components/patient/BookingConfirmation';
import { appointmentsService } from '../services/appointments';
import { toast } from 'react-toastify';
import WeatherCard from '../components/api/WeatherCard';

const PatientDashboard = () => {
  // const [state, setState] = useState(initialValue)
  const [selectedSlot, setSelectedSlot] = useState(null);
  const [confirmationOpen, setConfirmationOpen] = useState(false);
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [appointmentsRefreshKey, setAppointmentsRefreshKey] = useState(0);
  const [availabilityRefreshKey, setAvailabilityRefreshKey] = useState(0);

  const handleDateChange = (date) => {
    setSelectedDate(date ?? null);
  };

  const handleSlotSelect = (slot) => {
    setSelectedSlot(slot);
    setConfirmationOpen(true);
  };

  const handleConfirmBooking = async () => {
    try {
      if (!selectedSlot) return;
      await appointmentsService.create({ availability: selectedSlot.id });
      toast.success('Appointment booked!');
      setAppointmentsRefreshKey((prev) => prev + 1);
      setAvailabilityRefreshKey((prev) => prev + 1);
    } catch (error) {
      toast.error(error.response?.data?.error?.message || 'Booking failed');
    } finally {
      setConfirmationOpen(false);
      setSelectedSlot(null);
    }
  };

  const handleAppointmentCancelled = () => {
    setAppointmentsRefreshKey((prev) => prev + 1);
    setAvailabilityRefreshKey((prev) => prev + 1);
  };

  return (
    <Box sx={{ backgroundColor: '#f5f5f5', minHeight: '100vh', py: 4 }}>
      <Container maxWidth="lg">
        <Typography
          variant="h4"
          gutterBottom
          sx={{
            fontWeight: 600,
            color: '#1976d2',
            mb: 3
          }}
        >
          Patient Dashboard
        </Typography>
        <Grid container spacing={3}>
          <Grid item xs={12} md={8}>
            <Paper
              elevation={2}
              sx={{
                p: 3,
                borderRadius: 2,
                height: '100%'
              }}
            >
              <Typography variant="h6" gutterBottom sx={{ fontWeight: 600, mb: 2 }}>
                Search & Book Appointments
              </Typography>
              <Divider sx={{ mb: 3 }} />
              <AppointmentSearch
                onSelectSlot={handleSlotSelect}
                selectedDate={selectedDate}
                onDateChange={handleDateChange}
                refreshKey={availabilityRefreshKey}
              />
            </Paper>
          </Grid>
          <Grid item xs={12} md={4}>
            <Box sx={{ mb: 3 }}>
              <WeatherCard />
            </Box>
            <Paper
              elevation={2}
              sx={{
                p: 3,
                mb: 3,
                borderRadius: 2
              }}
            >
              <Typography variant="h6" gutterBottom sx={{ fontWeight: 600, mb: 2 }}>
                Calendar
              </Typography>
              <Divider sx={{ mb: 3 }} />
              <BookingCalendar value={selectedDate} onDateChange={handleDateChange} />
            </Paper>
            <Paper
              elevation={2}
              sx={{
                p: 3,
                borderRadius: 2
              }}
            >
              <Typography variant="h6" gutterBottom sx={{ fontWeight: 600, mb: 2 }}>
                Upcoming Appointments
              </Typography>
              <Divider sx={{ mb: 3 }} />
              <AppointmentList
                refreshKey={appointmentsRefreshKey}
                onCancel={handleAppointmentCancelled}
              />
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
    </Box>
  );
};

export default PatientDashboard;
