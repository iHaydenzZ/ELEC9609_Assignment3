import React, { useEffect, useState, useCallback } from 'react';
import { Card, CardContent, Typography, CardActions, Button, Grid } from '@mui/material';
import { appointmentsService } from '../../services/appointments';
import { formatDisplayDate, formatDisplayTime } from '../../utils/dateHelpers';
import LoadingSpinner from '../common/LoadingSpinner';
import { toast } from 'react-toastify';

const AppointmentList = ({ refreshKey = 0, onCancel }) => {
  const [appointments, setAppointments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [cancellingId, setCancellingId] = useState(null);

  const loadAppointments = useCallback(async (isMountedRef = { current: true }) => {
    setLoading(true);

    try {
      const response = await appointmentsService.listMine();
      if (!isMountedRef.current) return;
      setAppointments(response.data?.data || response.data || []);
    } catch (error) {
      console.error('Failed to load appointments', error);
      if (isMountedRef.current) {
        toast.error(error.response?.data?.error?.message || 'Failed to load appointments');
      }
    } finally {
      if (isMountedRef.current) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const isMountedRef = { current: true };
    loadAppointments(isMountedRef);

    return () => {
      isMountedRef.current = false;
    };
  }, [loadAppointments, refreshKey]);

  const handleCancel = async (appointmentId) => {
    if (cancellingId) return;
    const confirmCancel = window.confirm('Cancel this appointment? This time slot will become available again.');
    if (!confirmCancel) return;

    try {
      setCancellingId(appointmentId);
      await appointmentsService.cancel(appointmentId);
      toast.success('Appointment cancelled');
      setAppointments((prev) => prev.filter((appointment) => appointment.id !== appointmentId));
      onCancel?.();
    } catch (error) {
      console.error('Failed to cancel appointment', error);
      toast.error(error.response?.data?.error?.message || 'Failed to cancel appointment');
    } finally {
      setCancellingId(null);
    }
  };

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
              <Button
                size="small"
                color="error"
                onClick={() => handleCancel(appointment.id)}
                disabled={cancellingId === appointment.id}
              >
                {cancellingId === appointment.id ? 'Cancelling...' : 'Cancel'}
              </Button>
            </CardActions>
          </Card>
        </Grid>
      ))}
    </Grid>
  );
};

export default AppointmentList;
