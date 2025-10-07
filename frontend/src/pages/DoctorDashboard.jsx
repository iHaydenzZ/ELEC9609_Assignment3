import React from 'react';
import { Container, Grid, Paper, Typography } from '@mui/material';
import TodaySchedule from '../components/doctor/TodaySchedule';
import AvailabilityEditor from '../components/doctor/AvailabilityEditor';
import ExceptionDays from '../components/doctor/ExceptionDays';

const DoctorDashboard = () => (
  <Container maxWidth="lg" sx={{ py: 4 }}>
    <Typography variant="h4" gutterBottom>
      Doctor Dashboard
    </Typography>
    <Grid container spacing={3}>
      <Grid item xs={12} md={7}>
        <Paper sx={{ p: 3 }}>
          <TodaySchedule />
        </Paper>
      </Grid>
      <Grid item xs={12} md={5}>
        <Paper sx={{ p: 3, mb: 3 }}>
          <AvailabilityEditor />
        </Paper>
        <Paper sx={{ p: 3 }}>
          <ExceptionDays />
        </Paper>
      </Grid>
    </Grid>
  </Container>
);

export default DoctorDashboard;
