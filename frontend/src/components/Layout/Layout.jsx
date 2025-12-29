import React, { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import {
  AppBar,
  Box,
  Drawer,
  IconButton,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Toolbar,
  Typography,
  Avatar,
  Menu,
  MenuItem,
  Divider,
  Badge,
  Chip,
  Stack,
  useTheme,
  alpha,
} from '@mui/material';
import {
  Menu as MenuIcon,
  Dashboard as DashboardIcon,
  Gavel as GavelIcon,
  BarChart as BarChartIcon,
  Logout as LogoutIcon,
  Person as PersonIcon,
  Shield,
  NotificationsActive,
  Article,
  SupervisorAccount,
  Policy,
  AdminPanelSettings,
  Home,
  ManageAccounts,
  Settings as SettingsIcon,
  ChevronLeft,
  LightMode,
  DarkMode,
} from '@mui/icons-material';
import { useAuthStore } from '../../store/authStore';
import { useModerationStore } from '../../store/moderationStore';
import { authAPI } from '../../services/api';

const drawerWidth = 280;

const roleConfig = {
  user: {
    label: 'Community Member',
    color: 'default',
    icon: <PersonIcon />,
    gradient: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  },
  moderator: {
    label: 'Moderator',
    color: 'primary',
    icon: <Article />,
    gradient: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  },
  senior_moderator: {
    label: 'Senior Moderator',
    color: 'secondary',
    icon: <SupervisorAccount />,
    gradient: 'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)',
  },
  content_analyst: {
    label: 'Content Analyst',
    color: 'info',
    icon: <BarChartIcon />,
    gradient: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)',
  },
  policy_specialist: {
    label: 'Policy Specialist',
    color: 'warning',
    icon: <Policy />,
    gradient: 'linear-gradient(135deg, #fa709a 0%, #fee140 100%)',
  },
  admin: {
    label: 'Administrator',
    color: 'error',
    icon: <AdminPanelSettings />,
    gradient: 'linear-gradient(135deg, #ff6a00 0%, #ee0979 100%)',
  },
};

export default function Layout({ children }) {
  const theme = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const { user, logout, isModerator, canReviewAppeals, canViewAnalytics } = useAuthStore();
  const { pendingContent, pendingAppeals } = useModerationStore();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [anchorEl, setAnchorEl] = useState(null);

  const handleDrawerToggle = () => {
    setMobileOpen(!mobileOpen);
  };

  const handleProfileMenuOpen = (event) => {
    setAnchorEl(event.currentTarget);
  };

  const handleProfileMenuClose = () => {
    setAnchorEl(null);
  };

  const handleLogout = async () => {
    try {
      await authAPI.logout();
    } finally {
      logout();
      navigate('/login');
    }
  };

  const getMenuItems = () => {
    const items = [];

    items.push({
      text: 'Community Hub',
      icon: <Home />,
      path: '/community',
      description: 'Explore stories and content',
    });

    items.push({
      text: 'My Appeals',
      icon: <GavelIcon />,
      path: '/my-appeals',
      description: 'Track your submissions',
    });

    if (isModerator()) {
      items.push({
        text: 'Moderation',
        icon: <DashboardIcon />,
        path: '/dashboard',
        badge: pendingContent.length,
        description: 'Review pending content',
        divider: true,
      });
    }

    if (canReviewAppeals()) {
      items.push({
        text: 'Appeals Review',
        icon: <GavelIcon />,
        path: '/appeals',
        badge: pendingAppeals.length,
        description: 'Process user appeals',
      });
    }

    if (canViewAnalytics()) {
      items.push({
        text: 'Analytics',
        icon: <BarChartIcon />,
        path: '/analytics',
        description: 'View insights & metrics',
      });
    }

    if (user?.role === 'admin') {
      items.push({
        text: 'User Management',
        icon: <ManageAccounts />,
        path: '/user-management',
        description: 'Manage team members',
        divider: true,
      });
    }

    items.push({
      text: 'Settings',
      icon: <SettingsIcon />,
      path: '/settings',
      description: 'Account preferences',
    });

    return items;
  };

  const menuItems = getMenuItems();
  const currentRole = roleConfig[user?.role] || roleConfig.user;

  const getPageTitle = () => {
    const titles = {
      '/community': 'Community Hub',
      '/my-appeals': 'My Appeals',
      '/dashboard': 'Moderation Dashboard',
      '/appeals': 'Appeals Management',
      '/analytics': 'Analytics & Insights',
      '/user-management': 'User Management',
      '/settings': 'Account Settings',
    };

    if (location.pathname.startsWith('/stories/')) return 'Story Details';
    if (location.pathname.startsWith('/review/')) return 'Content Review';

    return titles[location.pathname] || 'SafeSpace AI';
  };

  const drawer = (
    <Box
      sx={{
        height: '100%',
        background: 'linear-gradient(180deg, #ffffff 0%, #f8f9fa 100%)',
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      {/* Logo Section */}
      <Box
        sx={{
          p: 3,
          background: currentRole.gradient,
          color: 'white',
        }}
      >
        <Stack direction="row" alignItems="center" spacing={2} sx={{ mb: 2 }}>
          <Box
            sx={{
              p: 1.5,
              borderRadius: 2,
              background: 'rgba(255, 255, 255, 0.2)',
              backdropFilter: 'blur(10px)',
            }}
          >
            <Shield sx={{ fontSize: 32 }} />
          </Box>
          <Box>
            <Typography variant="h5" fontWeight={700}>
              SafeSpace AI
            </Typography>
            <Typography variant="caption" sx={{ opacity: 0.9 }}>
              Community Safety
            </Typography>
          </Box>
        </Stack>

        {/* User Card */}
        <Box
          sx={{
            p: 2,
            borderRadius: 2,
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255, 255, 255, 0.2)',
          }}
        >
          <Stack direction="row" spacing={1.5} alignItems="center">
            <Avatar
              sx={{
                width: 48,
                height: 48,
                background: 'rgba(255, 255, 255, 0.3)',
                color: 'white',
                fontWeight: 700,
                fontSize: '1.25rem',
              }}
            >
              {user?.username?.charAt(0).toUpperCase()}
            </Avatar>
            <Box sx={{ flex: 1, minWidth: 0 }}>
              <Typography variant="subtitle2" fontWeight={600} noWrap>
                {user?.full_name || user?.username}
              </Typography>
              <Chip
                size="small"
                label={currentRole.label}
                sx={{
                  mt: 0.5,
                  height: 22,
                  background: 'rgba(255, 255, 255, 0.3)',
                  color: 'white',
                  fontWeight: 600,
                  fontSize: '0.7rem',
                  '& .MuiChip-icon': { color: 'white' },
                }}
                icon={currentRole.icon}
              />
            </Box>
          </Stack>
        </Box>
      </Box>

      {/* Navigation */}
      <List sx={{ flex: 1, px: 2, py: 3, overflow: 'auto' }}>
        {menuItems.map((item, index) => (
          <React.Fragment key={item.text}>
            {item.divider && <Divider sx={{ my: 2 }} />}
            <ListItem disablePadding sx={{ mb: 0.5 }}>
              <ListItemButton
                selected={location.pathname === item.path}
                onClick={() => navigate(item.path)}
                sx={{
                  borderRadius: 2,
                  py: 1.5,
                  transition: 'all 0.2s',
                  '&.Mui-selected': {
                    background: currentRole.gradient,
                    color: 'white',
                    '&:hover': {
                      background: currentRole.gradient,
                      opacity: 0.9,
                    },
                    '& .MuiListItemIcon-root': {
                      color: 'white',
                    },
                  },
                  '&:hover': {
                    background: alpha(theme.palette.primary.main, 0.08),
                  },
                }}
              >
                <ListItemIcon sx={{ minWidth: 44 }}>
                  {item.badge ? (
                    <Badge badgeContent={item.badge} color="error">
                      {item.icon}
                    </Badge>
                  ) : (
                    item.icon
                  )}
                </ListItemIcon>
                <ListItemText
                  primary={item.text}
                  secondary={item.description}
                  primaryTypographyProps={{
                    fontWeight: location.pathname === item.path ? 700 : 600,
                    fontSize: '0.9375rem',
                  }}
                  secondaryTypographyProps={{
                    fontSize: '0.75rem',
                    sx: {
                      color: location.pathname === item.path ? 'rgba(255,255,255,0.8)' : 'text.secondary',
                    },
                  }}
                />
              </ListItemButton>
            </ListItem>
          </React.Fragment>
        ))}
      </List>

      {/* Footer */}
      <Box sx={{ p: 2, borderTop: '1px solid', borderColor: 'divider' }}>
        <Typography variant="caption" color="text.secondary" display="block" align="center">
          © 2024 SafeSpace AI
        </Typography>
        <Typography variant="caption" color="text.secondary" display="block" align="center">
          v1.0.0 • Building Safer Communities
        </Typography>
      </Box>
    </Box>
  );

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      {/* AppBar */}
      <AppBar
        position="fixed"
        elevation={0}
        sx={{
          width: { sm: `calc(100% - ${drawerWidth}px)` },
          ml: { sm: `${drawerWidth}px` },
          background: 'rgba(255, 255, 255, 0.8)',
          backdropFilter: 'blur(20px)',
          borderBottom: '1px solid',
          borderColor: 'divider',
          color: 'text.primary',
        }}
      >
        <Toolbar sx={{ justifyContent: 'space-between' }}>
          <Stack direction="row" alignItems="center" spacing={2}>
            <IconButton
              color="inherit"
              edge="start"
              onClick={handleDrawerToggle}
              sx={{ display: { sm: 'none' } }}
            >
              <MenuIcon />
            </IconButton>
            <Box>
              <Typography variant="h6" fontWeight={700}>
                {getPageTitle()}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {new Date().toLocaleDateString('en-US', {
                  weekday: 'long',
                  year: 'numeric',
                  month: 'long',
                  day: 'numeric'
                })}
              </Typography>
            </Box>
          </Stack>

          <Stack direction="row" spacing={2} alignItems="center">
            {/* Notifications */}
            {isModerator() && pendingContent.length > 0 && (
              <IconButton
                sx={{
                  background: alpha(theme.palette.warning.main, 0.1),
                  '&:hover': {
                    background: alpha(theme.palette.warning.main, 0.2),
                  },
                }}
              >
                <Badge badgeContent={pendingContent.length} color="warning">
                  <NotificationsActive color="warning" />
                </Badge>
              </IconButton>
            )}

            {/* Profile Menu */}
            <IconButton onClick={handleProfileMenuOpen}>
              <Avatar
                sx={{
                  width: 40,
                  height: 40,
                  background: currentRole.gradient,
                  fontWeight: 700,
                }}
              >
                {user?.username?.charAt(0).toUpperCase()}
              </Avatar>
            </IconButton>
          </Stack>
        </Toolbar>
      </AppBar>

      {/* Profile Menu */}
      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleProfileMenuClose}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
        PaperProps={{
          sx: {
            mt: 1,
            minWidth: 240,
            borderRadius: 2,
            boxShadow: '0 4px 20px rgba(0,0,0,0.1)',
          },
        }}
      >
        <Box sx={{ px: 2, py: 1.5 }}>
          <Typography variant="subtitle2" fontWeight={600}>
            {user?.full_name || user?.username}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {user?.email || user?.username}
          </Typography>
          <Chip
            size="small"
            label={currentRole.label}
            sx={{ mt: 1, height: 22 }}
            color={currentRole.color}
            icon={currentRole.icon}
          />
        </Box>
        <Divider />
        <MenuItem onClick={() => { handleProfileMenuClose(); navigate('/settings'); }}>
          <ListItemIcon>
            <SettingsIcon fontSize="small" />
          </ListItemIcon>
          Settings
        </MenuItem>
        <MenuItem onClick={handleLogout} sx={{ color: 'error.main' }}>
          <ListItemIcon>
            <LogoutIcon fontSize="small" color="error" />
          </ListItemIcon>
          Logout
        </MenuItem>
      </Menu>

      {/* Drawer */}
      <Box component="nav" sx={{ width: { sm: drawerWidth }, flexShrink: { sm: 0 } }}>
        <Drawer
          variant="temporary"
          open={mobileOpen}
          onClose={handleDrawerToggle}
          ModalProps={{ keepMounted: true }}
          sx={{
            display: { xs: 'block', sm: 'none' },
            '& .MuiDrawer-paper': {
              boxSizing: 'border-box',
              width: drawerWidth,
              border: 'none',
            },
          }}
        >
          {drawer}
        </Drawer>
        <Drawer
          variant="permanent"
          sx={{
            display: { xs: 'none', sm: 'block' },
            '& .MuiDrawer-paper': {
              boxSizing: 'border-box',
              width: drawerWidth,
              border: 'none',
              boxShadow: '4px 0 20px rgba(0,0,0,0.05)',
            },
          }}
          open
        >
          {drawer}
        </Drawer>
      </Box>

      {/* Main Content */}
      <Box
        component="main"
        sx={{
          flexGrow: 1,
          width: { sm: `calc(100% - ${drawerWidth}px)` },
          minHeight: '100vh',
          background: 'linear-gradient(180deg, #fafafa 0%, #f0f0f0 100%)',
        }}
      >
        <Toolbar />
        <Box sx={{ p: 3 }}>
          {children}
        </Box>
      </Box>
    </Box>
  );
}
