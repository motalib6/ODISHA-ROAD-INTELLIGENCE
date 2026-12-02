import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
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
