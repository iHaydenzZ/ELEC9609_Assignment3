export const isValidEmail = (value) => /.+@.+\..+/.test((value || '').trim());

export const passwordRules = [
  {
    test: (value) => typeof value === 'string' && value.length >= 8,
    message: 'Password must be at least 8 characters',
  },
  {
    test: (value) => /[A-Z]/.test(value || ''),
    message: 'Password should include an uppercase letter',
  },
  {
    test: (value) => /[0-9]/.test(value || ''),
    message: 'Password should include a number',
  },
];

export const runPasswordValidation = (value) =>
  passwordRules.filter((rule) => !rule.test(value)).map((rule) => rule.message);
