import React from 'react';
import { Container, Box, Typography, Button, Paper } from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import { ROUTES } from '../utils/constants';

const HomePage = () => (
  <Box
    sx={{
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      backgroundColor: '#f5f5f5'
    }}
  >
    <Container maxWidth="md" sx={{ py: 8, flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
      <Box sx={{ textAlign: 'center' }}>
        <Typography
          variant="h2"
          gutterBottom
          sx={{
            fontWeight: 700,
            color: '#1976d2',
            mb: 3
          }}
        >
          Doctor Appointment System
        </Typography>
        <Typography
          variant="h5"
          color="text.secondary"
          sx={{ mb: 6, lineHeight: 1.6 }}
        >
          Manage your healthcare appointments with ease. Book, reschedule, and track your medical appointments all in one place.
        </Typography>

        <Paper
          elevation={2}
          sx={{
            display: 'inline-block',
            p: 4,
            borderRadius: 2,
            backgroundColor: 'white'
          }}
        >
          <Typography variant="h6" gutterBottom sx={{ mb: 3, fontWeight: 600 }}>
            Choose your role to get started
          </Typography>
          <Box sx={{ display: 'flex', gap: 2, flexDirection: { xs: 'column', sm: 'row' } }}>
            <Button
              component={RouterLink}
              to={ROUTES.LOGIN}
              size="large"
              variant="contained"
              sx={{
                py: 1.5,
                px: 4,
                fontSize: '1.1rem'
              }}
            >
              Login
            </Button>
            <Button
              component={RouterLink}
              to={ROUTES.REGISTER}
              size="large"
              variant="outlined"
              sx={{
                py: 1.5,
                px: 4,
                fontSize: '1.1rem'
              }}
            >
              Register
            </Button>
          </Box>
        </Paper>
      </Box>
    </Container>
  </Box>
);

export default HomePage;
