import React from 'react';
import { Container, Box, Typography, Button } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import { ROUTES } from '../utils/constants';

const HomePage = () => (
  <Container maxWidth="md" sx={{ py: 6 }}>
    <Box sx={{ textAlign: 'center' }}>
      <Typography variant="h3" gutterBottom>
        Dental Appointment Scheduling
      </Typography>
      <Typography variant="h6" color="text.secondary" sx={{ mb: 4 }}>
        Book and manage dental appointments for patients and doctors in one place.
      </Typography>
      <Button component={RouterLink} to={ROUTES.LOGIN} size="large" variant="contained">
        Get Started
      </Button>
    </Box>
  </Container>
);

export default HomePage;
