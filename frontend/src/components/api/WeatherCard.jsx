// frontend/src/components/api/WeatherCard.jsx
import React, { useEffect, useState } from "react";
import { 
  Card, 
  CardContent, 
  Typography, 
  CircularProgress, 
  Alert,
  Box,
  CardMedia,
  Divider,
  Fade,
  Chip
} from "@mui/material";
import { 
  WbSunny,
  Air,
  AccessTime,
  Cloud,
  Opacity,
  LocationOn
} from '@mui/icons-material';
import api from "../../services/api";

/**
 * Enhanced Weather Card Component
 * Displays current weather information for Sydney with visual elements
 */
const WeatherCard = () => {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  
  // Background image for the card based on temperature
  const getBackgroundImage = (temp) => {
    if (!temp) return "linear-gradient(120deg, #a1c4fd 0%, #c2e9fb 100%)";
    if (temp > 30) return "linear-gradient(to right, #fa709a 0%, #fee140 100%)"; // Hot
    if (temp > 20) return "linear-gradient(120deg, #f6d365 0%, #fda085 100%)"; // Warm
    if (temp > 10) return "linear-gradient(120deg, #89f7fe 0%, #66a6ff 100%)"; // Mild
    return "linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%)"; // Cool
  };

  // Weather icon based on temperature
  const getWeatherIcon = () => {
    if (!data) return <WbSunny fontSize="large" />;
    
    // In a real application, you would use data.weatherCondition to show appropriate icon
    if (data.temperature > 25) return <WbSunny fontSize="large" style={{color: '#f9d71c'}} />;
    if (data.temperature > 15) return <WbSunny fontSize="large" style={{color: '#f9a61c'}} />;
    return <Cloud fontSize="large" style={{color: '#78909c'}} />;
  };

  useEffect(() => {
    const fetchWeatherData = async () => {
      try {
        setLoading(true);
        const response = await api.get("/weather/sydney");
        setData(response.data.data);
        setError(null);
      } catch (err) {
        setError(err.message || "Failed to fetch weather data");
        setData(null);
      } finally {
        setLoading(false);
      }
    };

    fetchWeatherData();
    
    // Auto-refresh every 30 minutes
    const refreshInterval = setInterval(fetchWeatherData, 30 * 60 * 1000);
    return () => clearInterval(refreshInterval);
  }, []);

  if (loading) {
    return (
      <Card sx={{ mt: 3, minHeight: 200, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
        <CircularProgress size={40} thickness={4} color="primary" />
      </Card>
    );
  }

  if (error) {
    return (
      <Alert 
        severity="error" 
        sx={{ mt: 3 }}
        variant="outlined"
      >
        {error}
      </Alert>
    );
  }

  return (
    <Fade in={true} timeout={800}>
      <Card 
        sx={{ 
          mt: 3, 
          overflow: 'hidden',
          borderRadius: 4,
          boxShadow: '0 8px 32px rgba(0,0,0,0.1)',
          transition: "transform 0.3s ease, box-shadow 0.3s ease",
          "&:hover": {
            transform: "translateY(-8px)",
            boxShadow: '0 12px 40px rgba(0,0,0,0.15)',
          }
        }}
      >
        {/* Colorful top banner based on temperature */}
        <Box 
          sx={{ 
            height: 80, 
            background: data ? getBackgroundImage(data.temperature) : "linear-gradient(120deg, #a1c4fd 0%, #c2e9fb 100%)",
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
            px: 3
          }}
        >
          <Box display="flex" alignItems="center">
            <LocationOn sx={{ color: 'white', mr: 1 }} />
            <Typography variant="h5" fontWeight="bold" color="white">
              Sydney
            </Typography>
          </Box>
          <Chip 
            label="Live Data" 
            size="small"
            sx={{ 
              bgcolor: 'rgba(255,255,255,0.25)', 
              color: 'white',
              fontWeight: 'bold',
              backdropFilter: 'blur(4px)'
            }}
          />
        </Box>

        <CardContent sx={{ p: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 3 }}>
            <Box display="flex" alignItems="center">
              {getWeatherIcon()}
              <Typography variant="h3" fontWeight="bold" ml={2}>
                {data.temperature}°C
              </Typography>
            </Box>
            
            <Box sx={{ textAlign: 'right' }}>
              <Typography variant="body1" color="text.secondary">
                {new Date(data.time).toLocaleDateString('en-AU', { 
                  weekday: 'short',
                  month: 'short', 
                  day: 'numeric' 
                })}
              </Typography>
              <Box display="flex" alignItems="center" justifyContent="flex-end">
                <AccessTime fontSize="small" color="action" sx={{ mr: 0.5 }} />
                <Typography variant="body2" color="text.secondary">
                  {new Date(data.time).toLocaleTimeString('en-AU', { 
                    hour: '2-digit',
                    minute: '2-digit'
                  })}
                </Typography>
              </Box>
            </Box>
          </Box>
          
          <Divider sx={{ my: 2 }} />
          
          <Box sx={{ display: 'flex', justifyContent: 'space-around', mt: 3 }}>
            <Box sx={{ textAlign: 'center' }}>
              <Air color="primary" />
              <Typography variant="body1" fontWeight="medium" mt={1}>
                {data.windspeed} km/h
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Wind Speed
              </Typography>
            </Box>
            
            <Box sx={{ textAlign: 'center' }}>
              <Opacity color="info" />
              <Typography variant="body1" fontWeight="medium" mt={1}>
                65%
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Humidity
              </Typography>
            </Box>
            
            <Box sx={{ textAlign: 'center' }}>
              <WbSunny sx={{ color: '#f9a61c' }} />
              <Typography variant="body1" fontWeight="medium" mt={1}>
                9:55
              </Typography>
              <Typography variant="caption" color="text.secondary">
                Sunset
              </Typography>
            </Box>
          </Box>
        </CardContent>
      </Card>
    </Fade>
  );
};

export default WeatherCard;