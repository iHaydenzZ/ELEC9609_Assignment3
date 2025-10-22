import React, { useEffect, useState } from 'react';
import { TextField, Stack, Button, Alert, FormControl, InputLabel, Select, MenuItem } from '@mui/material';
import api from '../../services/api';

const DoctorProfileForm = () => {
  const [form, setForm] = useState({ name: '', phone: '', specialtyId: '' });
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState(null);
  const [err, setErr] = useState(null);
  const [specs, setSpecs] = useState([]);

  useEffect(() => {
    (async () => {
      try {
        // 读取医生个人资料
        const me = await api.get('/doctors/me');
        if (me.data?.ok) {
          const d = me.data.data || {};
          setForm({
            name: d.name || '',
            phone: d.phone || '',
            specialtyId: d.specialtyId || '',
          });
        } else {
          throw new Error(me.data?.error?.message || 'Failed to load profile');
        }

        // 读取专科列表
        const sp = await api.get('/clinics/specialties');
        if (sp.data?.ok) {
          setSpecs(sp.data.data || []);
        } else {
          throw new Error(sp.data?.error?.message || 'Failed to load specialties');
        }
      } catch (e) {
        setErr(e?.response?.data?.error?.message || e.message || 'Load failed');
      }
    })();
  }, []);

  const onChange = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const onSubmit = async () => {
    setSaving(true); setErr(null); setMsg(null);
    try {
      const res = await api.patch('/doctors/me', {
        name: form.name,
        phone: form.phone,
        specialtyId: form.specialtyId || null,
      });
      if (res.data?.ok) {
        const d = res.data.data || {};
        setForm({
          name: d.name || '',
          phone: d.phone || '',
          specialtyId: d.specialtyId || '',
        });
        setMsg('Profile updated');
      } else {
        throw new Error(res.data?.error?.message || 'Update failed');
      }
    } catch (e) {
      setErr(e?.response?.data?.error?.message || e.message || 'Update failed');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Stack spacing={2}>
      {err && <Alert severity="error">{err}</Alert>}
      {msg && <Alert severity="success">{msg}</Alert>}

      <TextField label="Name" value={form.name} onChange={onChange('name')} />
      <TextField label="Phone" value={form.phone} onChange={onChange('phone')} />

      <FormControl fullWidth>
        <InputLabel id="spec-label">Specialty</InputLabel>
        <Select
          labelId="spec-label"
          label="Specialty"
          value={form.specialtyId || ''}
          onChange={onChange('specialtyId')}
        >
          <MenuItem value=""><em>None</em></MenuItem>
          {specs.map(s => (
            <MenuItem key={s.id} value={s.id}>{s.name}</MenuItem>
          ))}
        </Select>
      </FormControl>

      <Button variant="contained" onClick={onSubmit} disabled={saving}>Save</Button>
    </Stack>
  );
};

export default DoctorProfileForm;
