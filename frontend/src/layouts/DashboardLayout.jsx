import React, { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  BarChart3,
  Bell,
  ChevronDown,
  Clock,
  LayoutDashboard,
  LineChart,
  MapPin,
  Menu,
  Moon,
  MoreVertical,
  Route,
  Search,
  Settings,
  Siren,
  Sun,
  TrafficCone,
  Video,
  X,
} from 'lucide-react';
import logoSvg from '../assets/logo.svg';
import { useTheme } from '../context/ThemeContext';
import { useLiveClock } from '../hooks/useLiveClock';
import NotificationPanel from '../components/NotificationPanel';

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/live-traffic', label: 'Live Traffic Monitoring', icon: TrafficCone },
  { to: '/camera-network', label: 'AI Camera Network', icon: Video },
  { to: '/traffic-intelligence', label: 'Traffic Intelligence', icon: LineChart },
  { to: '/accident-detection', label: 'Accident Detection', icon: AlertTriangle },
  { to: '/route-planner', label: 'Smart Route Planner', icon: Route },
  { to: '/emergency-desk', label: 'Emergency Response Desk', icon: Siren },
  { to: '/analytics', label: 'Analytics & Reports', icon: BarChart3 },
  { to: '/settings', label: 'Settings & Administration', icon: Settings },
];

const CORRIDORS = [
  'Bhubaneswar Smart Pilot (Primary)',
  'Cuttack Metro Corridor',
  'Bhubaneswar–Puri Expressway',
];

const INITIAL_NOTIFICATIONS = [
  {
    id: 'notif-1',
    type: 'accident',
    severity: 'error',
    tag: 'CRITICAL',
    title: 'Potential Collision — Rasulgarh Sq',
    message: 'CAM-BBS-014 flagged 2-vehicle lane stall on NH-16 Eastbound (94.8% conf).',
    time: '2 mins ago',
    unread: true,
  },
  {
    id: 'notif-2',
    type: 'congestion',
    severity: 'tertiary',
    tag: 'CONGESTION',
    title: 'Khandagiri Flyover Bottleneck',
    message: 'Queue length exceeded 420m; adaptive green-phase extension recommended.',
    time: '9 mins ago',
    unread: true,
  },
  {
    id: 'notif-3',
    type: 'emergency',
    severity: 'secondary',
    tag: '108 GREEN WAVE',
    title: 'Ambulance OD-02-EM-1084 Cleared',
    message: 'Green corridor active from Jayadev Vihar to AIIMS Bhubaneswar.',
    time: '16 mins ago',
    unread: true,
  },
];

const SEARCH_TARGETS = [
  ...NAV_ITEMS.map((i) => ({ label: i.label, to: i.to })),
  { label: 'Rasulgarh Square junction', to: '/traffic-intelligence' },
  { label: 'Khandagiri Chowk junction', to: '/traffic-intelligence' },
  { label: 'Jayadev Vihar junction', to: '/traffic-intelligence' },
  { label: 'Patia / Infocity junction', to: '/traffic-intelligence' },
  { label: 'Master Canteen Square junction', to: '/live-traffic' },
  { label: 'Camera network CAM-BBS', to: '/camera-network' },
  { label: 'Emergency desk 108 ambulance', to: '/emergency-desk' },
  { label: 'Accident detection incidents', to: '/accident-detection' },
];

export default function DashboardLayout() {
  const navigate = useNavigate();
  const [searchOpen, setSearchOpen] = useState(false);
  const { isDark, toggleTheme } = useTheme();
  const liveClock = useLiveClock();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [selectedCorridor, setSelectedCorridor] = useState(CORRIDORS[0]);
  const [searchQuery, setSearchQuery] = useState('');
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [notifications, setNotifications] = useState(INITIAL_NOTIFICATIONS);

  const unreadCount = notifications.filter((n) => n.unread).length;

  const handleMarkAllRead = () => {
    setNotifications((prev) => prev.map((n) => ({ ...n, unread: false })));
  };

  const handleDismissNotification = (id) => {
    setNotifications((prev) => prev.filter((n) => n.id !== id));
  };

  const renderSidebarContent = (onNavigate) => (
    <>
      <div className="flex flex-col gap-space-lg">
        {/* Brand Header */}
        <div className="flex items-center justify-between px-space-xs">
          <div className="flex items-center gap-space-sm">
            <img
              src={logoSvg}
              alt="Odisha Road Intelligence Logo"
              className="w-10 h-10 object-contain rounded-lg shadow-sm"
            />
            <div className="flex flex-col">
              <span className="font-headline-md text-headline-md text-on-surface leading-tight tracking-tight uppercase">
                ODISHA ROAD
              </span>
              <span className="font-badge-label text-badge-label text-primary tracking-widest uppercase">
                AI Traffic &amp; Emergency Ops
              </span>
            </div>
          </div>
          {onNavigate && (
            <button
              type="button"
              onClick={onNavigate}
              className="lg:hidden p-1.5 rounded-lg text-on-surface-variant hover:text-on-surface hover:bg-surface-container-high"
              aria-label="Close navigation menu"
            >
              <X className="w-5 h-5" />
            </button>
          )}
        </div>

        {/* Active Node Badge */}
        <div className="px-space-xs">
          <div className="flex items-center justify-between p-space-xs px-space-sm rounded-lg bg-surface-container-high/60 backdrop-blur-md">
            <div className="flex items-center gap-space-xs">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-secondary opacity-75" />
                <span className="relative inline-flex rounded-full h-2 w-2 bg-secondary" />
              </span>
              <span className="font-telemetry-sm text-telemetry-sm text-secondary uppercase">
                Active Node: 01
              </span>
            </div>
            <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              v4.2.0-ST
            </span>
          </div>
        </div>

        {/* Navigation Links */}
        <nav className="flex flex-col gap-space-xs" aria-label="Primary Navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={onNavigate}
                className={({ isActive }) =>
                  `flex items-center gap-space-sm px-space-md py-space-sm rounded-lg transition-all ${
                    isActive
                      ? 'bg-primary-container text-on-primary-container font-headline-md text-headline-md shadow-sm'
                      : 'text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface font-body-md text-body-md'
                  }`
                }
              >
                <Icon className="w-5 h-5 shrink-0" />
                <span className="truncate">{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      {/* Operator Footer */}
      <div className="flex flex-col gap-space-sm pt-space-md">
        <div className="p-space-sm rounded-xl bg-surface-container/70 backdrop-blur-lg flex items-center justify-between shadow-[0_1px_8px_rgba(0,0,0,0.04)] border border-outline-variant/15">
          <div className="flex items-center gap-space-sm">
            <div className="w-8 h-8 rounded-full bg-primary-container text-on-primary-container flex items-center justify-center font-headline-md text-body-sm font-bold shrink-0">
              RS
            </div>
            <div className="flex flex-col">
              <span className="font-title-sm text-title-sm text-on-surface">
                Rajesh S.
              </span>
              <span className="font-telemetry-sm text-telemetry-sm text-secondary">
                Chief Operator
              </span>
            </div>
          </div>
          <MoreVertical className="w-4 h-4 text-on-surface-variant cursor-pointer hover:text-on-surface" />
        </div>
        <div className="flex items-center justify-between px-space-xs font-telemetry-sm text-telemetry-sm text-on-surface-variant">
          <span>Command Center On-Duty</span>
          <span className="flex items-center gap-space-xs text-secondary">
            <span className="h-1.5 w-1.5 rounded-full bg-secondary" />
            99.8% Core
          </span>
        </div>
      </div>
    </>
  );

  return (
    <div className="min-h-screen bg-surface text-on-surface">
      {/* Desktop Fixed Sidebar (w-72) */}
      <aside className="hidden lg:flex fixed left-0 top-0 h-full w-72 bg-surface-container-low/80 backdrop-blur-xl z-50 flex-col justify-between p-space-md shadow-[0_1px_8px_rgba(0,0,0,0.04)] border-r border-outline-variant/15">
        {renderSidebarContent(null)}
      </aside>

      {/* Mobile Navigation Drawer */}
      {mobileMenuOpen && (
        <div className="lg:hidden fixed inset-0 z-50 flex">
          <div
            className="fixed inset-0 bg-surface-container-lowest/75 backdrop-blur-sm"
            onClick={() => setMobileMenuOpen(false)}
          />
          <aside className="relative w-72 max-w-[85vw] h-full bg-surface-container-low/95 backdrop-blur-xl flex flex-col justify-between p-space-md shadow-2xl border-r border-outline-variant/20 z-10 overflow-y-auto">
            {renderSidebarContent(() => setMobileMenuOpen(false))}
          </aside>
        </div>
      )}

      {/* Main Content Shell */}
      <div className="lg:pl-72">
        {/* Top Fixed Header */}
        <header className="fixed top-0 left-0 lg:left-72 right-0 h-16 bg-surface-container-lowest/80 backdrop-blur-xl z-40 flex items-center justify-between px-4 lg:px-gutter-desktop shadow-[0_1px_8px_rgba(0,0,0,0.04)] border-b border-outline-variant/15">
          <div className="flex items-center gap-space-sm lg:gap-space-md">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-lg bg-surface-container-high text-on-surface hover:bg-surface-bright transition-colors"
              aria-label="Open navigation menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            <div className="flex items-center gap-space-xs">
              <MapPin className="w-4 h-4 text-primary shrink-0" />
              <div className="relative">
                <select
                  value={selectedCorridor}
                  onChange={(e) => setSelectedCorridor(e.target.value)}
                  aria-label="Select monitoring corridor" title="Corridor context only — demo dataset is not filtered by corridor yet"
                  className="appearance-none bg-surface-container-high text-on-surface font-title-sm text-body-sm sm:text-title-sm pl-space-sm pr-8 py-space-xs rounded-lg cursor-pointer focus:outline-none focus:ring-1 focus:ring-primary/50"
                >
                  {CORRIDORS.map((corridor) => (
                    <option key={corridor} value={corridor}>
                      {corridor}
                    </option>
                  ))}
                </select>
                <ChevronDown className="w-4 h-4 absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none text-on-surface-variant" />
              </div>
            </div>

            <div className="hidden xl:flex items-center gap-space-xs px-space-sm py-space-xs rounded-full bg-surface-container-high/50 backdrop-blur-sm">
              <span className="relative flex h-2 w-2">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-secondary opacity-75" />
                <span className="relative inline-flex rounded-full h-2 w-2 bg-secondary" />
              </span>
              <span className="font-telemetry-sm text-telemetry-sm text-secondary uppercase">
                DEMO SIMULATION ACTIVE • WebSocket Connected (99.8% uptime)
              </span>
            </div>
          </div>

          <div className="flex items-center gap-space-sm lg:gap-space-md">
            {/* Search Input */}
            <div className="relative hidden md:block w-56 xl:w-72">
              <Search className="w-4 h-4 absolute left-space-sm top-1/2 -translate-y-1/2 text-on-surface-variant" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => { setSearchQuery(e.target.value); setSearchOpen(true); }}
                onFocus={() => setSearchOpen(true)}
                onBlur={() => setTimeout(() => setSearchOpen(false), 150)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    const hit = SEARCH_TARGETS.find((s) =>
                      s.label.toLowerCase().includes(searchQuery.trim().toLowerCase())
                    );
                    if (hit) { navigate(hit.to); setSearchOpen(false); }
                  }
                }}
                placeholder="Search junction, camera ID, incident #..."
                className="w-full bg-surface-container-high/80 text-on-surface placeholder:text-on-surface-variant pl-8 pr-space-sm py-space-xs rounded-lg font-body-sm text-body-sm focus:outline-none focus:ring-1 focus:ring-primary/50"
              />
              {searchOpen && searchQuery.trim() && (
                <div className="absolute top-full mt-1 left-0 right-0 rounded-lg bg-surface-container-high shadow-xl border border-outline-variant/30 overflow-hidden z-50">
                  {SEARCH_TARGETS.filter((s) =>
                    s.label.toLowerCase().includes(searchQuery.trim().toLowerCase())
                  ).slice(0, 6).map((s) => (
                    <button
                      key={s.label}
                      type="button"
                      onMouseDown={() => { navigate(s.to); setSearchOpen(false); }}
                      className="block w-full text-left px-space-sm py-space-xs font-body-sm text-body-sm text-on-surface hover:bg-surface-bright"
                    >
                      {s.label}
                    </button>
                  ))}
                  {SEARCH_TARGETS.filter((s) =>
                    s.label.toLowerCase().includes(searchQuery.trim().toLowerCase())
                  ).length === 0 && (
                    <div className="px-space-sm py-space-xs font-body-sm text-body-sm text-on-surface-variant">
                      No results for &quot;{searchQuery}&quot;
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Live IST Clock */}
            <div className="hidden sm:flex items-center gap-space-xs px-space-sm py-space-xs bg-surface-container-low rounded-lg font-telemetry-sm text-telemetry-sm text-on-surface-variant">
              <Clock className="w-3.5 h-3.5 text-primary" />
              <span id="live-telemetry-clock">{liveClock}</span>
            </div>

            {/* Notifications */}
            <div className="relative">
              <button
                type="button"
                onClick={() => setNotificationsOpen((prev) => !prev)}
                className="relative p-space-xs text-on-surface-variant hover:text-on-surface transition-colors rounded-lg hover:bg-surface-container-high"
                aria-label="Toggle notifications"
              >
                <Bell className="w-5 h-5" />
                {unreadCount > 0 && (
                  <span className="absolute -top-0.5 -right-0.5 flex h-4 w-4 items-center justify-center rounded-full bg-error text-on-error font-badge-label text-badge-label">
                    {unreadCount}
                  </span>
                )}
              </button>
              <NotificationPanel
                isOpen={notificationsOpen}
                onClose={() => setNotificationsOpen(false)}
                notifications={notifications}
                onMarkAllRead={handleMarkAllRead}
                onDismiss={handleDismissNotification}
              />
            </div>

            {/* Theme Toggle */}
            <button
              type="button"
              onClick={toggleTheme}
              id="theme-toggle"
              aria-label={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
              className="p-space-xs text-on-surface-variant hover:text-on-surface transition-colors rounded-lg bg-surface-container-high"
            >
              {isDark ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>

            {/* Profile */}
            <div className="hidden sm:flex items-center gap-space-xs pl-space-xs">
              <div className="w-8 h-8 rounded-full bg-primary-container text-on-primary-container flex items-center justify-center font-headline-md text-body-sm font-bold">
                RS
              </div>
              <div className="hidden xl:flex flex-col text-left">
                <span className="font-title-sm text-title-sm text-on-surface leading-none">
                  Rajesh S.
                </span>
                <span className="font-telemetry-sm text-telemetry-sm text-on-surface-variant leading-none mt-1">
                  Chief Operator
                </span>
              </div>
            </div>
          </div>
        </header>

        {/* Page Content */}
        <main className="relative pt-20 bg-surface min-h-screen w-full px-4 lg:px-gutter-desktop pb-space-xl">
          <Outlet context={{ selectedCorridor, searchQuery }} />
        </main>
      </div>
    </div>
  );
}
