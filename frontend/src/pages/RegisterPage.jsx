import React from 'react';
import { Container, Paper, Typography } from '@mui/material';
import RegisterForm from '../components/auth/RegisterForm';

const RegisterPage = () => (
  <Container maxWidth="sm" sx={{ py: 6 }}>
    <Paper elevation={3} sx={{ p: 4 }}>
      <Typography variant="h5" gutterBottom>
        Create Account
      </Typography>
      <RegisterForm />
    </Paper>
  </Container>
);

export default RegisterPage;
