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
  TextField,
} from '@mui/material';
import { Phone, Email } from '@mui/icons-material';
import { format } from 'date-fns';
import { useAuth } from '../../hooks/useAuth';
import { usePolling } from '../../hooks/usePolling';
import { appointmentsService } from '../../services/appointments';

const TodaySchedule = () => {
  const { user } = useAuth();
  const [slots, setSlots] = useState([]);
  const [selectedPatient, setSelectedPatient] = useState(null);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [selectedDate, setSelectedDate] = useState(format(new Date(), 'yyyy-MM-dd'));

  const fetchAllSlots = useCallback(async () => {
    if (!user) {
      return;
    }

    setLoading(true);
    try {
      // Fetch slots for selected date - backend will use authenticated user's doctor ID
      const response = await appointmentsService.getDoctorSchedule(
        null,  // Don't pass doctor_id, backend will use authenticated user
        selectedDate
      );
      setSlots(response.data || []);
    } catch (error) {
      console.error('Error fetching slots:', error);
      setSlots([]);
    } finally {
      setLoading(false);
    }
  }, [user, selectedDate]);

  useEffect(() => {
    fetchAllSlots();
  }, [fetchAllSlots]);

  usePolling(fetchAllSlots, 30000, Boolean(user));

  const isSlotExpired = (slot) => {
    // Use backend's isExpired flag if available, otherwise check client-side
    if (slot.isExpired !== undefined) {
      return slot.isExpired;
    }
    if (!slot.datetime) return false;
    const slotTime = new Date(slot.datetime);
    return slotTime < new Date();
  };

  const getStatusChip = (slot) => {
    const expired = isSlotExpired(slot);

    if (expired) {
      return <Chip size="small" color="warning" label="Expired" />;
    }

    if (!slot.isBooked) {
      return <Chip size="small" color="success" label="Available" />;
    }

    const statusConfig = {
      waiting: { color: 'primary', label: 'Booked' },
      finished: { color: 'default', label: 'Finished' },
    };

    const config = statusConfig[slot.status] || { color: 'primary', label: 'Booked' };
    return <Chip size="small" {...config} />;
  };

  if (!user) {
    return null;
  }

  return (
    <Box>
      <Box sx={{ mb: 2 }}>
        <TextField
          type="date"
          label="Select Date"
          value={selectedDate}
          onChange={(e) => setSelectedDate(e.target.value)}
          InputLabelProps={{ shrink: true }}
          fullWidth
          size="small"
        />
      </Box>
      <Card>
        <CardContent>
          {loading ? (
            <Typography>Loading time slots...</Typography>
          ) : slots.length === 0 ? (
            <Typography color="textSecondary">
              No time slots added yet.
            </Typography>
          ) : (
            <List>
              {slots.map((slot, index) => {
                const expired = isSlotExpired(slot);
                return (
                  <React.Fragment key={slot.id || index}>
                    <ListItem
                      button={slot.isBooked && !expired}
                      onClick={() => {
                        if (slot.isBooked && slot.patient && !expired) {
                          setSelectedPatient(slot.patient);
                          setDialogOpen(true);
                        }
                      }}
                      sx={{
                        opacity: expired ? 0.5 : 1,
                        backgroundColor: expired ? '#f5f5f5' : 'transparent',
                      }}
                    >
                      <ListItemAvatar>
                        <Avatar sx={{
                          bgcolor: expired ? 'grey.400' : (slot.isBooked ? 'primary.main' : 'success.main')
                        }}>
                          {expired ? 'E' : (slot.isBooked ? (slot.patient?.name?.charAt(0) || 'P') : 'A')}
                        </Avatar>
                      </ListItemAvatar>
                      <ListItemText
                        primary={
                          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                            <Typography variant="body1">
                              {slot.datetime
                                ? format(new Date(slot.datetime), 'h:mm a')
                                : 'TBC'}
                            </Typography>
                            <Typography variant="body1" sx={{ fontWeight: 'bold' }}>
                              {expired
                                ? 'Expired Slot'
                                : (slot.isBooked ? (slot.patient?.name || 'Patient') : 'Available Slot')
                              }
                            </Typography>
                            {getStatusChip(slot)}
                          </Box>
                        }
                        secondary={
                          <Typography variant="body2" color="textSecondary">
                            {slot.clinic ? `${slot.clinic} • ` : ''}
                            {slot.isBooked
                              ? `${slot.appointmentType || 'Consultation'} • ${slot.duration || 30} min`
                              : `${slot.duration || 30} min slot`
                            }
                          </Typography>
                        }
                      />
                    </ListItem>
                    {index < slots.length - 1 && <Divider component="li" />}
                  </React.Fragment>
                );
              })}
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
