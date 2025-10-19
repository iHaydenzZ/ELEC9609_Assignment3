import React from 'react';
import { useForm } from 'react-hook-form';
import { yupResolver } from '@hookform/resolvers/yup';
import * as yup from 'yup';
import { TextField, Button, Box, Alert } from '@mui/material';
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
  // Role removed; backend defaults to Patient
});

// Role selection removed

const RegisterForm = () => {
  const navigate = useNavigate();
  const {
    register,
    handleSubmit,
    formState: { errors },
    setError,
  } = useForm({
    resolver: yupResolver(schema),
    defaultValues: {},
  });

  const onSubmit = async (formData) => {
    try {
      await authService.register({
        name: formData.name,
        email: formData.email,
        password: formData.password,
        // Do not send role; backend will default to Patient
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
      {/* Role selection removed */}
      <Button type="submit" fullWidth variant="contained" sx={{ mt: 3 }}>
        Create Account
      </Button>
    </Box>
  );
};

export default RegisterForm;
