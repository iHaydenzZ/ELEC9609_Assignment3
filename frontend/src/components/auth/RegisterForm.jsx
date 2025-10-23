import React from 'react';
import { useForm } from 'react-hook-form';
import { yupResolver } from '@hookform/resolvers/yup';
import * as yup from 'yup';
import { TextField, Button, Box, Alert, MenuItem } from '@mui/material';
import { useNavigate } from 'react-router-dom';
import { authService } from '../../services/auth';
import { toast } from 'react-toastify';
import { ROUTES } from '../../utils/constants';

const schema = yup.object({
  name: yup.string().required('Name is required'),
  email: yup.string().email('Invalid email').required('Email is required'),
  password: yup
    .string()
    .min(8, 'Password must be at least 8 characters')
    .required('Password is required'),
  role: yup
    .string()
    .oneOf(['Patient', 'Doctor'], 'Role must be Patient or Doctor')
    .required('Role is required'),
});

// Role selection added

const RegisterForm = () => {
  const navigate = useNavigate();
  const {
    register,
    handleSubmit,
    formState: { errors },
    setError,
  } = useForm({
    resolver: yupResolver(schema),
    defaultValues: { role: 'Patient' },
  });

  const onSubmit = async (formData) => {
    try {
      await authService.register({
        name: formData.name,
        email: formData.email,
        password: formData.password,
        role: formData.role,
      });
      toast.success('Account created! Please log in.');
      navigate(ROUTES.LOGIN);
    } catch (error) {
      const message =
        error.response?.data?.error?.message || error.message || 'Registration failed';
      setError('general', { type: 'manual', message });
    }
  };

  return (
    <Box component="form" onSubmit={handleSubmit(onSubmit)} sx={{ mt: 2 }}>
      {errors.general && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {errors.general.message}
        </Alert>
      )}
      <TextField
        fullWidth
        label="Full Name"
        {...register('name')}
        error={!!errors.name}
        helperText={errors.name?.message}
        margin="normal"
      />
      <TextField
        fullWidth
        label="Email"
        {...register('email')}
        error={!!errors.email}
        helperText={errors.email?.message}
        margin="normal"
      />
      <TextField
        fullWidth
        label="Password"
        type="password"
        {...register('password')}
        error={!!errors.password}
        helperText={errors.password?.message}
        margin="normal"
      />
      <TextField
        select
        fullWidth
        label="Role"
        {...register('role')}
        error={!!errors.role}
        helperText={errors.role?.message || 'Choose Patient or Doctor'}
        margin="normal"
        defaultValue="Patient"
      >
        <MenuItem value="Patient">Patient</MenuItem>
        <MenuItem value="Doctor">Doctor</MenuItem>
      </TextField>
      <Button type="submit" fullWidth variant="contained" sx={{ mt: 3 }}>
        Create Account
      </Button>
    </Box>
  );
};

export default RegisterForm;
