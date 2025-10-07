import React from 'react';
import { Alert } from '@mui/material';

const ErrorMessage = ({ error }) => {
  if (!error) return null;
  return (
    <Alert severity="error" sx={{ mb: 2 }}>
      {typeof error === 'string' ? error : error.message}
    </Alert>
  );
};

export default ErrorMessage;
