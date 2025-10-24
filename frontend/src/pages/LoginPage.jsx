// frontend/src/pages/LoginPage.jsx
import React from 'react';
import { Container, Paper, Typography, Box } from '@mui/material';
import LoginForm from '../components/auth/LoginForm';
// === ADD: weather card ===
import WeatherCard from '../components/api/WeatherCard';


const LoginPage = () => (
  <Box
    sx={{
      minHeight: '100vh',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      backgroundColor: '#f5f5f5'
    }}
  >
    <Container maxWidth="sm">
      <Box sx={{ textAlign: 'center', mb: 4 }}>
        <Typography
          variant="h3"
          component="h1"
          gutterBottom
          sx={{
            fontWeight: 700,
            color: '#1976d2',
            mb: 1
          }}
        >
          Doctor Appointment System
        </Typography>
        <Typography
          variant="h5"
          color="text.secondary"
          sx={{ mb: 4 }}
        >
          Welcome Back
        </Typography>
      </Box>
      <Paper
        elevation={3}
        sx={{
          p: 4,
          borderRadius: 2
        }}
      >
        <Typography variant="h5" gutterBottom sx={{ mb: 3, fontWeight: 600 }}>
          Sign In
        </Typography>
        <LoginForm />
      </Paper>
      <Box sx={{ mt: 3 }}>
        <WeatherCard />
      </Box>
    </Container>
  </Box>
);

export default LoginPage;
