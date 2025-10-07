import React, { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Card,
  CardContent,
  Typography,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
  Avatar,
  Chip,
  Divider,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Button,
} from '@mui/material';
import { Phone, Email } from '@mui/icons-material';
import { format } from 'date-fns';
import { useAuth } from '../../hooks/useAuth';
import { usePolling } from '../../hooks/usePolling';
import { appointmentsService } from '../../services/appointments';

const TodaySchedule = () => {
  const { user } = useAuth();
  const [appointments, setAppointments] = useState([]);
  const [selectedPatient, setSelectedPatient] = useState(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [loading, setLoading] = useState(true);

  const fetchTodaySchedule = useCallback(async () => {
    if (!user) {
      return;
    }

    setLoading(true);
    try {
      const response = await appointmentsService.getDoctorSchedule(
        user.id,
        format(new Date(), 'yyyy-MM-dd')
      );
      setAppointments(response.data || []);
    } catch (error) {
      console.error('Error fetching schedule:', error);
      setAppointments([]);
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    fetchTodaySchedule();
  }, [fetchTodaySchedule]);

  usePolling(fetchTodaySchedule, 30000, Boolean(user));

  const getStatusChip = (status) => {
    const statusConfig = {
      scheduled: { color: 'primary', label: 'Scheduled' },
      in_progress: { color: 'warning', label: 'In Progress' },
      completed: { color: 'success', label: 'Completed' },
      cancelled: { color: 'error', label: 'Cancelled' },
      no_show: { color: 'default', label: 'No Show' },
    };

    const config = statusConfig[status] || statusConfig.scheduled;
    return <Chip size="small" {...config} />;
  };

  if (!user) {
    return null;
  }

  return (
    <Box>
      <Typography variant="h5" gutterBottom>
        Today's Schedule — {format(new Date(), 'MMMM dd, yyyy')}
      </Typography>

      <Card>
        <CardContent>
          {loading ? (
            <Typography>Loading schedule...</Typography>
          ) : appointments.length === 0 ? (
            <Typography color="textSecondary">
              No appointments scheduled for today yet.
            </Typography>
          ) : (
            <List>
              {appointments.map((appointment, index) => (
                <React.Fragment key={appointment.id || index}>
                  <ListItem
                    button
                    onClick={() => {
                      setSelectedPatient(appointment.patient);
                      setDialogOpen(true);
                    }}
                  >
                    <ListItemAvatar>
                      <Avatar>{appointment.patient?.name?.charAt(0) || 'P'}</Avatar>
                    </ListItemAvatar>
                    <ListItemText
                      primary={
                        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                          <Typography variant="body1">
                            {appointment.datetime
                              ? format(new Date(appointment.datetime), 'h:mm a')
                              : 'TBC'}
                          </Typography>
                          <Typography variant="body1" sx={{ fontWeight: 'bold' }}>
                            {appointment.patient?.name || 'Patient'}
                          </Typography>
                          {getStatusChip(appointment.status)}
                        </Box>
                      }
                      secondary={
                        <Typography variant="body2" color="textSecondary">
                          {(appointment.appointmentType || 'Consultation') + ' • ' + (appointment.duration || 30) + ' min'}
                        </Typography>
                      }
                    />
                  </ListItem>
                  {index < appointments.length - 1 && <Divider component="li" />}
                </React.Fragment>
              ))}
            </List>
          )}
        </CardContent>
      </Card>

      <Dialog open={dialogOpen} onClose={() => setDialogOpen(false)} maxWidth="sm" fullWidth>
        <DialogTitle>Patient Details</DialogTitle>
        <DialogContent>
          {selectedPatient ? (
            <Box>
              <Typography variant="h6" gutterBottom>
                {selectedPatient.name || 'Patient'}
              </Typography>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 2 }}>
                <Phone fontSize="small" />
                <Typography>{selectedPatient.phone || 'N/A'}</Typography>
              </Box>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mt: 1 }}>
                <Email fontSize="small" />
                <Typography>{selectedPatient.email || 'N/A'}</Typography>
              </Box>
            </Box>
          ) : (
            <Typography>No patient details available.</Typography>
          )}
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDialogOpen(false)}>Close</Button>
        </DialogActions>
      </Dialog>
    </Box>
  );
};

export default TodaySchedule;
