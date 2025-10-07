import React from 'react';
import { Container, Paper, Typography } from '@mui/material';
import LoginForm from '../components/auth/LoginForm';

const LoginPage = () => (
  <Container maxWidth="sm" sx={{ py: 6 }}>
    <Paper elevation={3} sx={{ p: 4 }}>
      <Typography variant="h5" gutterBottom>
        Sign In
      </Typography>
      <LoginForm />
    </Paper>
  </Container>
);

export default LoginPage;
