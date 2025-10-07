import React from 'react';
import { Dialog, DialogTitle, DialogContent, DialogActions, Button, Typography } from '@mui/material';
import { formatDisplayDate, formatDisplayTime } from '../../utils/dateHelpers';

const BookingConfirmation = ({ open, slot, onConfirm, onCancel }) => (
  <Dialog open={open} onClose={onCancel} maxWidth="sm" fullWidth>
    <DialogTitle>Confirm Appointment</DialogTitle>
    <DialogContent>
      {slot ? (
        <>
          <Typography variant="subtitle1" gutterBottom>
            Dr. {slot.doctorName || 'Assigned'}
          </Typography>
          <Typography variant="body2">
            Date: {formatDisplayDate(slot.datetime)}
          </Typography>
          <Typography variant="body2">
            Time: {formatDisplayTime(slot.datetime)}
          </Typography>
          {slot.clinic && (
            <Typography variant="body2">Clinic: {slot.clinic}</Typography>
          )}
        </>
      ) : (
        <Typography>No appointment slot selected.</Typography>
      )}
    </DialogContent>
    <DialogActions>
      <Button onClick={onCancel}>Cancel</Button>
      <Button onClick={onConfirm} variant="contained" disabled={!slot}>
        Confirm Booking
      </Button>
    </DialogActions>
  </Dialog>
);

export default BookingConfirmation;
