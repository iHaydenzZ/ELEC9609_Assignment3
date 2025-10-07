import React, { useState } from 'react';
import { Box, TextField, Button, Alert } from '@mui/material';
import { authService } from '../../services/auth';

const TwoFactorAuth = ({ onSuccess }) => {
  const [code, setCode] = useState('');
  const [error, setError] = useState(null);

  const handleSubmit = async (event) => {
    event.preventDefault();
    try {
      await authService.verifyTwoFactor(code);
      setError(null);
      onSuccess?.();
    } catch (err) {
      setError(err.response?.data?.error?.message || 'Invalid verification code');
    }
  };

  return (
    <Box component="form" onSubmit={handleSubmit} sx={{ mt: 2 }}>
      {error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}
      <TextField
        fullWidth
        label="6-digit code"
        value={code}
        onChange={(e) => setCode(e.target.value)}
        inputProps={{ maxLength: 6 }}
      />
      <Button type="submit" variant="contained" fullWidth sx={{ mt: 2 }}>
        Verify
      </Button>
    </Box>
  );
};

export default TwoFactorAuth;
