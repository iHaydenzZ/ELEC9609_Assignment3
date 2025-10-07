import React from 'react';
import { Box, Typography } from '@mui/material';

const Footer = () => (
  <Box component="footer" sx={{ mt: 6, py: 4, textAlign: 'center', borderTop: '1px solid #eee' }}>
    <Typography variant="body2" color="text.secondary">
      © {new Date().getFullYear()} Dental Appointment Scheduling System
    </Typography>
  </Box>
);

export default Footer;
