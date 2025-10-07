import React from 'react';
import { Container, Grid, Paper, Typography, Box, Divider } from '@mui/material';
import TodaySchedule from '../components/doctor/TodaySchedule';
import AvailabilityEditor from '../components/doctor/AvailabilityEditor';
import ExceptionDays from '../components/doctor/ExceptionDays';

const DoctorDashboard = () => (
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
        Doctor Dashboard
      </Typography>
      <Grid container spacing={3}>
        <Grid item xs={12} md={7}>
          <Paper
            elevation={2}
            sx={{
              p: 3,
              borderRadius: 2,
              height: '100%'
            }}
          >
            <Typography variant="h6" gutterBottom sx={{ fontWeight: 600, mb: 2 }}>
              Today's Schedule
            </Typography>
            <Divider sx={{ mb: 3 }} />
            <TodaySchedule />
          </Paper>
        </Grid>
        <Grid item xs={12} md={5}>
          <Paper
            elevation={2}
            sx={{
              p: 3,
              mb: 3,
              borderRadius: 2
            }}
          >
            <Typography variant="h6" gutterBottom sx={{ fontWeight: 600, mb: 2 }}>
              Manage Availability
            </Typography>
            <Divider sx={{ mb: 3 }} />
            <AvailabilityEditor />
          </Paper>
          <Paper
            elevation={2}
            sx={{
              p: 3,
              borderRadius: 2
            }}
          >
            <Typography variant="h6" gutterBottom sx={{ fontWeight: 600, mb: 2 }}>
              Exception Days
            </Typography>
            <Divider sx={{ mb: 3 }} />
            <ExceptionDays />
          </Paper>
        </Grid>
      </Grid>
    </Container>
  </Box>
);

export default DoctorDashboard;
