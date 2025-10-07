import React from 'react';
import { Container, Typography, Paper, Box } from '@mui/material';

const AdminPanel = () => (
  <Container maxWidth="md" sx={{ py: 4 }}>
    <Typography variant="h4" gutterBottom>
      Admin Panel
    </Typography>
    <Paper sx={{ p: 3 }}>
      <Box>
        <Typography variant="body1">
          Administrative tools will appear here. Use Django admin for now.
        </Typography>
      </Box>
    </Paper>
  </Container>
);

export default AdminPanel;
