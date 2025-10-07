import React from 'react';
import { Card, CardContent, Typography, Box } from '@mui/material';
import { formatDisplayDate } from '../../utils/dateHelpers';

const PatientDetails = ({ patient }) => {
  if (!patient) {
    return null;
  }

  return (
    <Card sx={{ mt: 3 }}>
      <CardContent>
        <Typography variant="h6" gutterBottom>
          Patient Details
        </Typography>
        <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 2 }}>
          <Box>
            <Typography variant="subtitle2">Name</Typography>
            <Typography>{patient.name || 'N/A'}</Typography>
          </Box>
          <Box>
            <Typography variant="subtitle2">Email</Typography>
            <Typography>{patient.email || 'N/A'}</Typography>
          </Box>
          <Box>
            <Typography variant="subtitle2">Phone</Typography>
            <Typography>{patient.phone || 'N/A'}</Typography>
          </Box>
          <Box>
            <Typography variant="subtitle2">Last Visit</Typography>
            <Typography>{formatDisplayDate(patient.lastVisit)}</Typography>
          </Box>
        </Box>
        {patient.notes && (
          <Box sx={{ mt: 3 }}>
            <Typography variant="subtitle2">Notes</Typography>
            <Typography variant="body2" color="text.secondary">
              {patient.notes}
            </Typography>
          </Box>
        )}
      </CardContent>
    </Card>
  );
};

export default PatientDetails;
