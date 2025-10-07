import { format, parseISO } from 'date-fns';

export const formatDisplayDate = (value) => {
  if (!value) return '';
  const date = typeof value === 'string' ? parseISO(value) : value;
  return format(date, 'dd MMM yyyy');
};

export const formatDisplayTime = (value) => {
  if (!value) return '';
  const date = typeof value === 'string' ? parseISO(value) : value;
  return format(date, 'h:mm a');
};
