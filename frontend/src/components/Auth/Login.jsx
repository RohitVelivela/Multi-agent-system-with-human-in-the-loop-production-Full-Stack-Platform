import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  Card,
  CardContent,
  Container,
  TextField,
  Typography,
  Alert,
  CircularProgress,
  Tabs,
  Tab,
  Divider,
  Chip,
  Stack,
  InputAdornment,
  IconButton,
  Fade,
  Zoom,
} from '@mui/material';
import {
  Shield,
  Visibility,
  VisibilityOff,
  AutoAwesome,
  Security,
  Speed,
  Psychology,
} from '@mui/icons-material';
import { authAPI } from '../../services/api';
import { useAuthStore } from '../../store/authStore';

export default function Login() {
  const navigate = useNavigate();
  const { login } = useAuthStore();
  const [tabValue, setTabValue] = useState(0);
  const [formData, setFormData] = useState({
    username: '',
    password: '',
  });
  const [registerData, setRegisterData] = useState({
    username: '',
    password: '',
    confirmPassword: '',
    full_name: '',
    email: '',
    phone: '',
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(null);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
    setError(null);
  };

  const handleRegisterChange = (e) => {
    setRegisterData({
      ...registerData,
      [e.target.name]: e.target.value,
    });
    setError(null);
  };

  const handleTabChange = (event, newValue) => {
    setTabValue(newValue);
    setError(null);
    setSuccess(null);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const data = await authAPI.login(formData.username, formData.password);
      login(data.user, data.token);
      if (data.user.role === 'user') {
        navigate('/community');
      } else {
        navigate('/community');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid credentials');
    } finally {
      setLoading(false);
    }
  };

  const handleRegisterSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setSuccess(null);

    if (registerData.password !== registerData.confirmPassword) {
      setError('Passwords do not match');
      setLoading(false);
      return;
    }

    if (registerData.password.length < 6) {
      setError('Password must be at least 6 characters long');
      setLoading(false);
      return;
    }

    try {
      await authAPI.register({
        username: registerData.username,
        password: registerData.password,
        full_name: registerData.full_name,
        email: registerData.email || null,
        phone: registerData.phone || null,
      });

      setSuccess('Registration successful! Please login with your credentials.');
      setRegisterData({
        username: '',
        password: '',
        confirmPassword: '',
        full_name: '',
        email: '',
        phone: '',
      });

      setTimeout(() => {
        setTabValue(0);
        setSuccess(null);
      }, 2000);

    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        position: 'relative',
        overflow: 'hidden',
        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 50%, #f093fb 100%)',
        '&::before': {
          content: '""',
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'radial-gradient(circle at 20% 50%, rgba(99, 102, 241, 0.3) 0%, transparent 50%)',
        },
        '&::after': {
          content: '""',
          position: 'absolute',
          top: 0,
          left: 0,
          right: 0,
          bottom: 0,
          background: 'radial-gradient(circle at 80% 80%, rgba(236, 72, 153, 0.3) 0%, transparent 50%)',
        },
      }}
    >
      <Container maxWidth="lg">
        <Stack direction={{ xs: 'column', md: 'row' }} spacing={4} alignItems="center">
          {/* Left Side - Hero Section */}
          <Zoom in timeout={600}>
            <Box
              sx={{
                flex: 1,
                textAlign: { xs: 'center', md: 'left' },
                color: 'white',
                zIndex: 1,
                display: { xs: 'none', md: 'block' },
              }}
            >
              <Box sx={{ display: 'flex', alignItems: 'center', mb: 3, justifyContent: { xs: 'center', md: 'flex-start' } }}>
                <Shield sx={{ fontSize: 80, mr: 2, filter: 'drop-shadow(0 4px 12px rgba(255,255,255,0.3))' }} />
                <Typography variant="h2" fontWeight={800} sx={{ textShadow: '0 2px 20px rgba(0,0,0,0.2)' }}>
                  SafeSpace AI
                </Typography>
              </Box>

              <Typography
                variant="h5"
                sx={{
                  mb: 4,
                  fontWeight: 500,
                  opacity: 0.95,
                  textShadow: '0 2px 10px rgba(0,0,0,0.1)',
                }}
              >
                AI-Powered Community Safety Platform
              </Typography>

              <Stack spacing={3}>
                {[
                  { icon: <Psychology />, title: 'AI-Powered Analysis', desc: 'Multi-agent system with advanced ML models' },
                  { icon: <Security />, title: 'Human Oversight', desc: 'Human-in-the-loop for critical decisions' },
                  { icon: <Speed />, title: 'Fast & Accurate', desc: 'Real-time processing with 99%+ accuracy' },
                ].map((feature, index) => (
                  <Fade in timeout={800 + index * 200} key={index}>
                    <Box
                      sx={{
                        display: 'flex',
                        alignItems: 'center',
                        gap: 2,
                        p: 2,
                        borderRadius: 3,
                        background: 'rgba(255, 255, 255, 0.1)',
                        backdropFilter: 'blur(10px)',
                        border: '1px solid rgba(255, 255, 255, 0.2)',
                      }}
                    >
                      <Box
                        sx={{
                          p: 1.5,
                          borderRadius: 2,
                          background: 'rgba(255, 255, 255, 0.2)',
                          display: 'flex',
                        }}
                      >
                        {React.cloneElement(feature.icon, { sx: { fontSize: 28 } })}
                      </Box>
                      <Box>
                        <Typography variant="h6" fontWeight={600}>
                          {feature.title}
                        </Typography>
                        <Typography variant="body2" sx={{ opacity: 0.9 }}>
                          {feature.desc}
                        </Typography>
                      </Box>
                    </Box>
                  </Fade>
                ))}
              </Stack>
            </Box>
          </Zoom>

          {/* Right Side - Login/Register Card */}
          <Fade in timeout={800}>
            <Box sx={{ flex: 1, maxWidth: 520, width: '100%', zIndex: 1 }}>
              <Card
                elevation={0}
                sx={{
                  borderRadius: 4,
                  background: 'rgba(255, 255, 255, 0.95)',
                  backdropFilter: 'blur(20px)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                  boxShadow: '0 20px 60px rgba(0, 0, 0, 0.3)',
                }}
              >
                <CardContent sx={{ p: { xs: 3, sm: 5 } }}>
                  {/* Header */}
                  <Box sx={{ textAlign: 'center', mb: 4 }}>
                    <Box
                      sx={{
                        display: 'inline-flex',
                        p: 2,
                        borderRadius: 3,
                        background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                        mb: 2,
                      }}
                    >
                      <Shield sx={{ fontSize: 48, color: 'white' }} />
                    </Box>
                    <Typography variant="h4" fontWeight={700} gutterBottom>
                      Welcome to SafeSpace AI
                    </Typography>
                    <Typography variant="body1" color="text.secondary">
                      Building safer online communities together
                    </Typography>
                  </Box>

                  {error && (
                    <Alert
                      severity="error"
                      sx={{ mb: 3, borderRadius: 2 }}
                      onClose={() => setError(null)}
                    >
                      {error}
                    </Alert>
                  )}

                  {success && (
                    <Alert
                      severity="success"
                      sx={{ mb: 3, borderRadius: 2 }}
                      onClose={() => setSuccess(null)}
                    >
                      {success}
                    </Alert>
                  )}

                  <Tabs
                    value={tabValue}
                    onChange={handleTabChange}
                    sx={{
                      mb: 3,
                      '& .MuiTabs-indicator': {
                        height: 3,
                        borderRadius: '3px 3px 0 0',
                      },
                    }}
                    variant="fullWidth"
                  >
                    <Tab label="Sign In" sx={{ fontWeight: 600, fontSize: '1rem' }} />
                    <Tab label="Register" sx={{ fontWeight: 600, fontSize: '1rem' }} />
                  </Tabs>

                  {tabValue === 0 ? (
                    <form onSubmit={handleSubmit}>
                      <TextField
                        fullWidth
                        label="Username"
                        name="username"
                        value={formData.username}
                        onChange={handleChange}
                        margin="normal"
                        required
                        autoFocus
                        sx={{ mb: 2 }}
                      />
                      <TextField
                        fullWidth
                        label="Password"
                        name="password"
                        type={showPassword ? 'text' : 'password'}
                        value={formData.password}
                        onChange={handleChange}
                        margin="normal"
                        required
                        sx={{ mb: 3 }}
                        InputProps={{
                          endAdornment: (
                            <InputAdornment position="end">
                              <IconButton
                                onClick={() => setShowPassword(!showPassword)}
                                edge="end"
                              >
                                {showPassword ? <VisibilityOff /> : <Visibility />}
                              </IconButton>
                            </InputAdornment>
                          ),
                        }}
                      />
                      <Button
                        fullWidth
                        type="submit"
                        variant="contained"
                        size="large"
                        disabled={loading}
                        sx={{
                          py: 1.5,
                          background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                          '&:hover': {
                            background: 'linear-gradient(135deg, #5568d3 0%, #63408b 100%)',
                          },
                        }}
                      >
                        {loading ? <CircularProgress size={24} color="inherit" /> : 'Sign In'}
                      </Button>
                    </form>
                  ) : (
                    <form onSubmit={handleRegisterSubmit}>
                      <TextField
                        fullWidth
                        label="Username"
                        name="username"
                        value={registerData.username}
                        onChange={handleRegisterChange}
                        margin="normal"
                        required
                        autoFocus
                        inputProps={{ minLength: 3, maxLength: 50 }}
                        helperText="3-50 characters"
                      />
                      <TextField
                        fullWidth
                        label="Full Name"
                        name="full_name"
                        value={registerData.full_name}
                        onChange={handleRegisterChange}
                        margin="normal"
                        required
                      />
                      <TextField
                        fullWidth
                        label="Email (Optional)"
                        name="email"
                        type="email"
                        value={registerData.email}
                        onChange={handleRegisterChange}
                        margin="normal"
                      />
                      <TextField
                        fullWidth
                        label="Phone (Optional)"
                        name="phone"
                        value={registerData.phone}
                        onChange={handleRegisterChange}
                        margin="normal"
                      />
                      <TextField
                        fullWidth
                        label="Password"
                        name="password"
                        type={showPassword ? 'text' : 'password'}
                        value={registerData.password}
                        onChange={handleRegisterChange}
                        margin="normal"
                        required
                        inputProps={{ minLength: 6 }}
                        helperText="Minimum 6 characters"
                        InputProps={{
                          endAdornment: (
                            <InputAdornment position="end">
                              <IconButton
                                onClick={() => setShowPassword(!showPassword)}
                                edge="end"
                              >
                                {showPassword ? <VisibilityOff /> : <Visibility />}
                              </IconButton>
                            </InputAdornment>
                          ),
                        }}
                      />
                      <TextField
                        fullWidth
                        label="Confirm Password"
                        name="confirmPassword"
                        type={showConfirmPassword ? 'text' : 'password'}
                        value={registerData.confirmPassword}
                        onChange={handleRegisterChange}
                        margin="normal"
                        required
                        sx={{ mb: 3 }}
                        InputProps={{
                          endAdornment: (
                            <InputAdornment position="end">
                              <IconButton
                                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                                edge="end"
                              >
                                {showConfirmPassword ? <VisibilityOff /> : <Visibility />}
                              </IconButton>
                            </InputAdornment>
                          ),
                        }}
                      />
                      <Button
                        fullWidth
                        type="submit"
                        variant="contained"
                        size="large"
                        disabled={loading}
                        sx={{
                          py: 1.5,
                          background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                          '&:hover': {
                            background: 'linear-gradient(135deg, #5568d3 0%, #63408b 100%)',
                          },
                        }}
                      >
                        {loading ? <CircularProgress size={24} color="inherit" /> : 'Register'}
                      </Button>
                    </form>
                  )}

                  <Divider sx={{ my: 4 }} />

                  {/* Moderation Flow */}
                  <Box
                    sx={{
                      p: 3,
                      borderRadius: 3,
                      background: 'linear-gradient(135deg, rgba(99, 102, 241, 0.1) 0%, rgba(236, 72, 153, 0.1) 100%)',
                      border: '1px solid rgba(99, 102, 241, 0.2)',
                    }}
                  >
                    <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
                      <AutoAwesome sx={{ mr: 1, color: 'primary.main' }} />
                      <Typography variant="subtitle1" fontWeight={700}>
                        How SafeSpace AI Works
                      </Typography>
                    </Box>
                    <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                      {['Submit', 'AI Analysis', 'Review', 'Decision', 'Appeal'].map((step, index) => (
                        <React.Fragment key={index}>
                          <Chip
                            label={`${index + 1}. ${step}`}
                            size="small"
                            sx={{
                              fontWeight: 600,
                              background: index === 1 ? 'primary.main' : 'grey.200',
                              color: index === 1 ? 'white' : 'text.primary',
                            }}
                          />
                          {index < 4 && (
                            <Typography variant="caption" sx={{ alignSelf: 'center', mx: 0.5 }}>
                              →
                            </Typography>
                          )}
                        </React.Fragment>
                      ))}
                    </Stack>
                  </Box>
                </CardContent>
              </Card>
            </Box>
          </Fade>
        </Stack>
      </Container>
    </Box>
  );
}
