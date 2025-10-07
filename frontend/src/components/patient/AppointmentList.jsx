import React, { useEffect, useState } from 'react';
import { Card, CardContent, Typography, CardActions, Button, Grid } from '@mui/material';
import { appointmentsService } from '../../services/appointments';
import { formatDisplayDate, formatDisplayTime } from '../../utils/dateHelpers';
import LoadingSpinner from '../common/LoadingSpinner';

const AppointmentList = () => {
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadAppointments = async () => {
      try {
        const response = await appointmentsService.listMine();
        setAppointments(response.data?.data || response.data || []);
      } catch (error) {
        console.error('Failed to load appointments', error);
      } finally {
        setLoading(false);
      }
    };

    loadAppointments();
  }, []);

  if (loading) {
    return <LoadingSpinner />;
  }

  if (appointments.length === 0) {
    return (
      <Typography variant="body2" color="text.secondary">
        No appointments scheduled.
      </Typography>
    );
  }

  return (
    <Grid container spacing={2}>
      {appointments.map((appointment) => (
        <Grid item xs={12} md={6} key={appointment.id}>
          <Card>
            <CardContent>
              <Typography variant="h6">{appointment.doctor_name || 'Assigned Doctor'}</Typography>
              <Typography color="text.secondary">
                {formatDisplayDate(appointment.start_time)} • {formatDisplayTime(appointment.start_time)}
              </Typography>
              {appointment.clinic && (
                <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                  Clinic: {appointment.clinic}
                </Typography>
              )}
              {appointment.status && (
                <Typography variant="body2" sx={{ mt: 1 }}>
                  Status: {appointment.status}
                </Typography>
              )}
            </CardContent>
            <CardActions>
              <Button size="small" disabled>
                Cancel (coming soon)
              </Button>
            </CardActions>
          </Card>
        </Grid>
      ))}
    </Grid>
  );
};

export default AppointmentList;
