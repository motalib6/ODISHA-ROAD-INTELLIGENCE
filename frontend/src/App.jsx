import React from 'react';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import { useEffect } from 'react';

function ScrollToTop() {
  const { pathname } = useLocation();
  useEffect(() => { window.scrollTo({ top: 0, left: 0 }); }, [pathname]);
  return null;
}
import { ThemeProvider } from './context/ThemeContext';
import DashboardLayout from './layouts/DashboardLayout';
import OverviewPage from './pages/OverviewPage';
import LiveTrafficPage from './pages/LiveTrafficPage';
import CameraNetworkPage from './pages/CameraNetworkPage';
import TrafficIntelligencePage from './pages/TrafficIntelligencePage';
import AccidentDetectionPage from './pages/AccidentDetectionPage';
import RoutePlannerPage from './pages/RoutePlannerPage';
import EmergencyDeskPage from './pages/EmergencyDeskPage';
import AnalyticsReportsPage from './pages/AnalyticsReportsPage';
import SettingsPage from './pages/SettingsPage';

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <ScrollToTop />
        <Routes>
          <Route element={<DashboardLayout />}>
            <Route path="/" element={<OverviewPage />} />
            <Route path="/live-traffic" element={<LiveTrafficPage />} />
            <Route path="/camera-network" element={<CameraNetworkPage />} />
            <Route path="/traffic-intelligence" element={<TrafficIntelligencePage />} />
            <Route path="/accident-detection" element={<AccidentDetectionPage />} />
            <Route path="/route-planner" element={<RoutePlannerPage />} />
            <Route path="/emergency-desk" element={<EmergencyDeskPage />} />
            <Route path="/analytics" element={<AnalyticsReportsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ThemeProvider>
  );
}
