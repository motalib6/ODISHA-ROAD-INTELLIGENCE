/**
 * SYNTHETIC MOCK DATA — ODISHA ROAD INTELLIGENCE (ADMIN, EMERGENCY & ANALYTICS)
 * ---------------------------------------------------------------------------
 * All telemetry, 108/112 CAD hand-offs, hospital readiness, analytics metrics,
 * and PKI audit hashes in this file are clearly labeled synthetic simulation data
 * for the Smart Odisha Hackathon demonstration.
 */

export const INITIAL_EMERGENCY_INCIDENTS = [
  {
    id: '#ACC-2025-0842',
    shortId: '#ACC-0842',
    location: 'NH-16 Khandagiri Flyover Descent',
    corridorTag: 'GIS: NH-16 KHANDAGIRI CORRIDOR',
    cameraId: 'CAM-BBSR-042',
    timestamp: '14:28 IST',
    type: 'Multi-Vehicle Collision',
    status: 'verified',
    badgeLabel: 'High Severity',
    priority: 'P1 - Critical',
    severity: 'critical',
    aiConfidence: 96,
    peakImpact: '42g Peak Impact',
    debrisRadius: '12m Debris Radius',
    elapsed: '03m 56s',
    statusSummary: 'Verified • CAD Packaged',
    greenWaveActive: true,
    preemptedSignals: 6,
    cadTransmitted: true,
    mapImage:
      'https://lh3.googleusercontent.com/aida-public/AB6AXuCO_gXIqGqVkDSOaqkIGeGW7WqCtGO2BmP6xpTVzENXMm6590FUAEC1OeX2dvID2ykmQmsJGCVpRDyEuzV_j3fwRu6bHeEZvS2DPcVqulwizDitjM7HWX9f0-az84t7RvmwoqdTpCensuNyQCDtuyyBxZHv1WHx89SNTCbuYQBpwvBhJqFignC6r6hhO5L35-QWzN4o7tmobpuUKFBWPQdkfeEIGRNv8yvGBq__x_5A',
    snapshotImage:
      'https://lh3.googleusercontent.com/aida-public/AB6AXuAVYqwBCKOf5rpocUn9hbgFFYA_ilGsP2XmIouTzBftLH0YCgG23ASs4u6dPayu3U4eXqZeyJv6akdgeEyZSlKJnzUzFKHBaLcYT8uqcXt6SeLmOi7UrDH6g8Tm1bPMuqq40M1nzcBdKZO2f_Pa0jTmfwebBl_rMM2Yf1jWYNnib2Xu-hvkedBuWsryuSGyfZ1m2Go0CZEUdz_T6QgYEppGR9510HZlVIOmiJQYiT7g',
    hospital: {
      name: 'AIIMS Bhubaneswar Trauma Wing',
      distance: '4.2 km',
      status: 'Bed Ready',
    },
    units: [
      {
        id: 'UNIT-14',
        name: '108 Ambulance Unit #14 (ALS)',
        eta: 'ETA 4 min',
        detail: '2.1 km away • Green-Wave Active',
        status: 'En Route',
        primary: true,
      },
      {
        id: 'PCR-09',
        name: 'PCR Van 09 (Traffic Police)',
        eta: 'On-Site',
        detail: 'Perimeter & Lane Diversion',
        status: 'On-Site',
        primary: false,
      },
    ],
    timeline: [
      { label: 'Alert Generated', time: '14:28:12 IST', state: 'done' },
      { label: 'Operator Verified', time: '14:29:05 IST', state: 'done' },
      { label: '108/112 Prepared', time: '14:29:22 IST', state: 'done' },
      { label: 'Acknowledged', time: '14:30:10 IST', state: 'active' },
      { label: 'Resolved', time: 'Pending', state: 'pending' },
    ],
  },
  {
    id: '#ACC-2025-0843',
    shortId: '#ACC-0843',
    location: 'Jayadev Vihar Square',
    corridorTag: 'GIS: JAYADEV VIHAR CORRIDOR',
    cameraId: 'CAM-BBSR-014',
    timestamp: '14:31 IST',
    type: 'Two-Wheeler Skid',
    status: 'pending',
    badgeLabel: 'Pending',
    priority: 'P2 - Urgent',
    severity: 'moderate',
    aiConfidence: 91,
    peakImpact: '19g Peak Impact',
    debrisRadius: '6m Debris Radius',
    elapsed: '01m 14s',
    statusSummary: '91% AI Conf • Triage',
    greenWaveActive: false,
    preemptedSignals: 0,
    cadTransmitted: false,
    mapImage:
      'https://lh3.googleusercontent.com/aida-public/AB6AXuCO_gXIqGqVkDSOaqkIGeGW7WqCtGO2BmP6xpTVzENXMm6590FUAEC1OeX2dvID2ykmQmsJGCVpRDyEuzV_j3fwRu6bHeEZvS2DPcVqulwizDitjM7HWX9f0-az84t7RvmwoqdTpCensuNyQCDtuyyBxZHv1WHx89SNTCbuYQBpwvBhJqFignC6r6hhO5L35-QWzN4o7tmobpuUKFBWPQdkfeEIGRNv8yvGBq__x_5A',
    snapshotImage:
      'https://lh3.googleusercontent.com/aida-public/AB6AXuAVYqwBCKOf5rpocUn9hbgFFYA_ilGsP2XmIouTzBftLH0YCgG23ASs4u6dPayu3U4eXqZeyJv6akdgeEyZSlKJnzUzFKHBaLcYT8uqcXt6SeLmOi7UrDH6g8Tm1bPMuqq40M1nzcBdKZO2f_Pa0jTmfwebBl_rMM2Yf1jWYNnib2Xu-hvkedBuWsryuSGyfZ1m2Go0CZEUdz_T6QgYEppGR9510HZlVIOmiJQYiT7g',
    hospital: {
      name: 'Kalinga Hospital Trauma Unit',
      distance: '2.8 km',
      status: 'Bed Ready',
    },
    units: [
      {
        id: 'UNIT-07',
        name: '108 Ambulance Unit #07 (BLS)',
        eta: 'Standby',
        detail: '1.6 km away • Awaiting CAD Dispatch',
        status: 'Standby',
        primary: true,
      },
    ],
    timeline: [
      { label: 'Alert Generated', time: '14:31:02 IST', state: 'done' },
      { label: 'Operator Verified', time: 'Awaiting', state: 'active' },
      { label: '108/112 Prepared', time: 'Pending', state: 'pending' },
      { label: 'Acknowledged', time: 'Pending', state: 'pending' },
      { label: 'Resolved', time: 'Pending', state: 'pending' },
    ],
  },
  {
    id: '#ACC-2025-0841',
    shortId: '#ACC-0841',
    location: 'Cuttack Road Near Rasulgarh',
    corridorTag: 'GIS: RASULGARH INTER-CORRIDOR',
    cameraId: 'CAM-BBSR-013',
    timestamp: '14:19 IST',
    type: 'Rear-End Collision',
    status: 'verified',
    badgeLabel: 'En Route',
    priority: 'P2 - Moderate',
    severity: 'moderate',
    aiConfidence: 94,
    peakImpact: '26g Peak Impact',
    debrisRadius: '8m Debris Radius',
    elapsed: '12m 40s',
    statusSummary: 'Unit #14 En Route',
    greenWaveActive: false,
    preemptedSignals: 0,
    cadTransmitted: true,
    mapImage:
      'https://lh3.googleusercontent.com/aida-public/AB6AXuCO_gXIqGqVkDSOaqkIGeGW7WqCtGO2BmP6xpTVzENXMm6590FUAEC1OeX2dvID2ykmQmsJGCVpRDyEuzV_j3fwRu6bHeEZvS2DPcVqulwizDitjM7HWX9f0-az84t7RvmwoqdTpCensuNyQCDtuyyBxZHv1WHx89SNTCbuYQBpwvBhJqFignC6r6hhO5L35-QWzN4o7tmobpuUKFBWPQdkfeEIGRNv8yvGBq__x_5A',
    snapshotImage:
      'https://lh3.googleusercontent.com/aida-public/AB6AXuAVYqwBCKOf5rpocUn9hbgFFYA_ilGsP2XmIouTzBftLH0YCgG23ASs4u6dPayu3U4eXqZeyJv6akdgeEyZSlKJnzUzFKHBaLcYT8uqcXt6SeLmOi7UrDH6g8Tm1bPMuqq40M1nzcBdKZO2f_Pa0jTmfwebBl_rMM2Yf1jWYNnib2Xu-hvkedBuWsryuSGyfZ1m2Go0CZEUdz_T6QgYEppGR9510HZlVIOmiJQYiT7g',
    hospital: {
      name: 'SCB Medical Center Cuttack',
      distance: '6.1 km',
      status: 'Bed Ready',
    },
    units: [
      {
        id: 'UNIT-18',
        name: '108 Ambulance Unit #18 (ALS)',
        eta: 'ETA 2 min',
        detail: '0.9 km away • Priority Lane',
        status: 'En Route',
        primary: true,
      },
      {
        id: 'PCR-12',
        name: 'PCR Van 12 (Highway Patrol)',
        eta: 'On-Site',
        detail: 'Traffic Flow Diversion Active',
        status: 'On-Site',
        primary: false,
      },
    ],
    timeline: [
      { label: 'Alert Generated', time: '14:19:08 IST', state: 'done' },
      { label: 'Operator Verified', time: '14:19:41 IST', state: 'done' },
      { label: '108/112 Prepared', time: '14:20:04 IST', state: 'done' },
      { label: 'Acknowledged', time: '14:21:15 IST', state: 'active' },
      { label: 'Resolved', time: 'Pending', state: 'pending' },
    ],
  },
  {
    id: '#ACC-2025-0839',
    shortId: '#ACC-0839',
    location: 'Master Canteen Flyover',
    corridorTag: 'GIS: MASTER CANTEEN FLYOVER',
    cameraId: 'CAM-BBSR-015',
    timestamp: '14:04 IST',
    type: 'Stalled Heavy Vehicle',
    status: 'verified',
    badgeLabel: 'On-Site',
    priority: 'P3 - Standard',
    severity: 'low',
    aiConfidence: 89,
    peakImpact: '11g Peak Impact',
    debrisRadius: '14m Debris Radius',
    elapsed: '27m 12s',
    statusSummary: 'PCR Van 09 On-Site',
    greenWaveActive: false,
    preemptedSignals: 0,
    cadTransmitted: true,
    mapImage:
      'https://lh3.googleusercontent.com/aida-public/AB6AXuCO_gXIqGqVkDSOaqkIGeGW7WqCtGO2BmP6xpTVzENXMm6590FUAEC1OeX2dvID2ykmQmsJGCVpRDyEuzV_j3fwRu6bHeEZvS2DPcVqulwizDitjM7HWX9f0-az84t7RvmwoqdTpCensuNyQCDtuyyBxZHv1WHx89SNTCbuYQBpwvBhJqFignC6r6hhO5L35-QWzN4o7tmobpuUKFBWPQdkfeEIGRNv8yvGBq__x_5A',
    snapshotImage:
      'https://lh3.googleusercontent.com/aida-public/AB6AXuAVYqwBCKOf5rpocUn9hbgFFYA_ilGsP2XmIouTzBftLH0YCgG23ASs4u6dPayu3U4eXqZeyJv6akdgeEyZSlKJnzUzFKHBaLcYT8uqcXt6SeLmOi7UrDH6g8Tm1bPMuqq40M1nzcBdKZO2f_Pa0jTmfwebBl_rMM2Yf1jWYNnib2Xu-hvkedBuWsryuSGyfZ1m2Go0CZEUdz_T6QgYEppGR9510HZlVIOmiJQYiT7g',
    hospital: {
      name: 'Capital Hospital Unit 6',
      distance: '1.9 km',
      status: 'Standby',
    },
    units: [
      {
        id: 'PCR-09',
        name: 'PCR Van 09 (Traffic Police)',
        eta: 'On-Site',
        detail: 'Crane Recovery Requested',
        status: 'On-Site',
        primary: true,
      },
    ],
    timeline: [
      { label: 'Alert Generated', time: '14:04:00 IST', state: 'done' },
      { label: 'Operator Verified', time: '14:04:38 IST', state: 'done' },
      { label: '108/112 Prepared', time: '14:05:10 IST', state: 'done' },
      { label: 'Acknowledged', time: '14:06:02 IST', state: 'done' },
      { label: 'Resolved', time: 'On-Site Clearance', state: 'active' },
    ],
  },
  {
    id: '#ACC-2025-0844',
    shortId: '#ACC-0844',
    location: 'Patia KIIT Square',
    corridorTag: 'GIS: NANDANKANAN PATIA CORRIDOR',
    cameraId: 'CAM-BBSR-028',
    timestamp: '14:33 IST',
    type: 'Brake-Lock Near-Miss',
    status: 'pending',
    badgeLabel: 'Pending',
    priority: 'P2 - Triage',
    severity: 'moderate',
    aiConfidence: 87,
    peakImpact: '15g Peak Impact',
    debrisRadius: '4m Debris Radius',
    elapsed: '00m 42s',
    statusSummary: '87% AI Conf • Triage',
    greenWaveActive: false,
    preemptedSignals: 0,
    cadTransmitted: false,
    mapImage:
      'https://lh3.googleusercontent.com/aida-public/AB6AXuCO_gXIqGqVkDSOaqkIGeGW7WqCtGO2BmP6xpTVzENXMm6590FUAEC1OeX2dvID2ykmQmsJGCVpRDyEuzV_j3fwRu6bHeEZvS2DPcVqulwizDitjM7HWX9f0-az84t7RvmwoqdTpCensuNyQCDtuyyBxZHv1WHx89SNTCbuYQBpwvBhJqFignC6r6hhO5L35-QWzN4o7tmobpuUKFBWPQdkfeEIGRNv8yvGBq__x_5A',
    snapshotImage:
      'https://lh3.googleusercontent.com/aida-public/AB6AXuAVYqwBCKOf5rpocUn9hbgFFYA_ilGsP2XmIouTzBftLH0YCgG23ASs4u6dPayu3U4eXqZeyJv6akdgeEyZSlKJnzUzFKHBaLcYT8uqcXt6SeLmOi7UrDH6g8Tm1bPMuqq40M1nzcBdKZO2f_Pa0jTmfwebBl_rMM2Yf1jWYNnib2Xu-hvkedBuWsryuSGyfZ1m2Go0CZEUdz_T6QgYEppGR9510HZlVIOmiJQYiT7g',
    hospital: {
      name: 'KIMS Bhubaneswar',
      distance: '1.4 km',
      status: 'Bed Ready',
    },
    units: [
      {
        id: 'UNIT-21',
        name: '108 Ambulance Unit #21 (BLS)',
        eta: 'Standby',
        detail: '1.1 km away • Ready for Dispatch',
        status: 'Standby',
        primary: true,
      },
    ],
    timeline: [
      { label: 'Alert Generated', time: '14:33:05 IST', state: 'done' },
      { label: 'Operator Verified', time: 'Awaiting', state: 'active' },
      { label: '108/112 Prepared', time: 'Pending', state: 'pending' },
      { label: 'Acknowledged', time: 'Pending', state: 'pending' },
      { label: 'Resolved', time: 'Pending', state: 'pending' },
    ],
  },
];

export const INITIAL_WORKFLOW_LOG = [
  {
    id: 'log-1',
    title: 'Green-Wave Preemption Activated',
    meta: '14:30:24 IST • 6 Signals',
    tone: 'secondary',
  },
  {
    id: 'log-2',
    title: 'Ambulance Unit #14 Acknowledged',
    meta: '14:30:10 IST • ALS Crew',
    tone: 'primary',
  },
  {
    id: 'log-3',
    title: '108/112 CAD Payload Sent',
    meta: '14:29:22 IST • Simulated',
    tone: 'primary',
  },
  {
    id: 'log-4',
    title: 'Operator Rajesh S. Verified',
    meta: '14:29:05 IST • P1 Critical',
    tone: 'secondary',
  },
  {
    id: 'log-5',
    title: 'AI Alert Flagged (CAM-BBSR-042)',
    meta: '14:28:12 IST • 96% Conf',
    tone: 'error',
  },
];

export const ANALYTICS_DATE_RANGES = [
  'Last 30 Days (01 Nov - 01 Dec 2026)',
  'Last 7 Days (24 Nov - 01 Dec 2026)',
  'Q3 FY2026-27 Comprehensive',
  'Year to Date (YTD 2026)',
];

export const ANALYTICS_CORRIDORS = [
  'All Corridors',
  'NH-16 Flyover',
  'Janpath Corridor',
  'Cuttack-Puri Bypass',
];

export const ANALYTICS_SHIFTS = [
  'All Shifts (24/7 Consolidated)',
  'Morning Peak (08:00 - 12:00)',
  'Evening Rush (17:00 - 21:30)',
  'Night Corridor (22:00 - 05:00)',
];

export const ANALYTICS_SEVERITIES = [
  'All Severities',
  'Critical (P1)',
  'Moderate (P2)',
  'Minor (P3)',
];

export const WEEKLY_SLA_SERIES = [
  { week: 'W1: Nov 01-07', critical: 7, moderate: 13, minor: 12, sla: 5.4 },
  { week: 'W2: Nov 08-14', critical: 5, moderate: 10, minor: 14, sla: 4.8 },
  { week: 'W3: Nov 15-21', critical: 3, moderate: 8, minor: 10, sla: 3.9 },
  { week: 'W4: Nov 22-28', critical: 2, moderate: 6, minor: 9, sla: 3.6 },
  { week: 'Nov 29-Dec 01', critical: 1, moderate: 5, minor: 7, sla: 3.4 },
];

export const ARTERIAL_PERFORMANCE_ROWS = [
  {
    segment: 'NH-16 Khandagiri Flyover',
    corridor: 'NH-16 Flyover',
    avgSpeed: '32 km/h',
    velocityDelta: '+14%',
    delayIndex: '1.42',
    incidents: 38,
    status: 'MODERATE',
    dotColor: 'tertiary',
  },
  {
    segment: 'Rasulgarh Inter-Corridor Gateway',
    corridor: 'NH-16 Flyover',
    avgSpeed: '24 km/h',
    velocityDelta: '+8%',
    delayIndex: '1.85',
    incidents: 44,
    status: 'CHOKEPOINT',
    dotColor: 'error',
  },
  {
    segment: 'Jayadev Vihar Junction',
    corridor: 'Janpath Corridor',
    avgSpeed: '29 km/h',
    velocityDelta: '+19%',
    delayIndex: '1.30',
    incidents: 26,
    status: 'MODERATE',
    dotColor: 'tertiary',
  },
  {
    segment: 'Janpath Expressway',
    corridor: 'Janpath Corridor',
    avgSpeed: '41 km/h',
    velocityDelta: '+28%',
    delayIndex: '1.08',
    incidents: 12,
    status: 'OPTIMAL',
    dotColor: 'primary',
  },
  {
    segment: 'Nandankanan Road / Patia',
    corridor: 'Janpath Corridor',
    avgSpeed: '38 km/h',
    velocityDelta: '+22%',
    delayIndex: '1.14',
    incidents: 15,
    status: 'OPTIMAL',
    dotColor: 'primary',
  },
  {
    segment: 'Cuttack-Puri Bypass Link',
    corridor: 'Cuttack-Puri Bypass',
    avgSpeed: '45 km/h',
    velocityDelta: '+11%',
    delayIndex: '1.05',
    incidents: 7,
    status: 'OPTIMAL',
    dotColor: 'primary',
  },
];

export const BLACKSPOT_CLUSTERS = [
  {
    id: 1,
    title: '1. Rasulgarh Ingress Ramp',
    corridor: 'NH-16 Flyover',
    count: '19 Incidents',
    badgeTone: 'error',
    description:
      'Heavy vehicle merging friction during evening peak (18:00 - 21:00). High blind-spot collision rate.',
  },
  {
    id: 2,
    title: '2. Khandagiri Flyover Descent',
    corridor: 'NH-16 Flyover',
    count: '14 Incidents',
    badgeTone: 'tertiary',
    description:
      'Downhill deceleration shockwaves during monsoonal wet conditions.',
  },
  {
    id: 3,
    title: '3. Jayadev Vihar North Roundabout',
    corridor: 'Janpath Corridor',
    count: '9 Incidents',
    badgeTone: 'neutral',
    description:
      'Two-wheeler sideswipes during uncontrolled left merges into bus bay.',
  },
];

export const SLA_TIERS = [
  {
    label: '< 3 Minutes (Rapid / Pre-emptive Green Wave)',
    value: '62% (88 incidents)',
    percent: 62,
    colorClass: 'bg-secondary',
    textClass: 'text-secondary',
  },
  {
    label: '3 – 5 Minutes (Standard Protocol SLA)',
    value: '33% (47 incidents)',
    percent: 33,
    colorClass: 'bg-primary',
    textClass: 'text-primary',
  },
  {
    label: '> 5 Minutes (Delayed • Non-Preempted Lanes)',
    value: '5% (7 incidents)',
    percent: 5,
    colorClass: 'bg-error',
    textClass: 'text-error',
  },
];

export const COMPLIANCE_DOSSIERS = [
  {
    id: 'dossier-1',
    title: 'Bhubaneswar Urban Mobility & Safety Monthly Audit',
    subtitle: 'Cycle: 01 Nov – 30 Nov 2026 • Published Dec 01',
    format: 'PDF (14.2 MB)',
    recipient: 'Odisha State Road Transport Corp (OSRTC)',
    status: 'Ready • Signed',
    hash: 'SHA-256: 8f3c...b01e',
    iconType: 'pdf',
    summary:
      'Comprehensive 30-day mobility audit covering 142 verified incidents, 94.6% Golden Hour SLA compliance, and 4.2 tons CO2 mitigation across 42 adaptive signal junctions.',
  },
  {
    id: 'dossier-2',
    title: 'AI Edge Camera Network SLA & Hardware Health Audit',
    subtitle: 'Optical uptime • Inference latency • Node calibration',
    format: 'PDF (8.4 MB)',
    recipient: 'Bhubaneswar Smart City Command (ICMC)',
    status: 'Ready • Signed',
    hash: 'SHA-256: 3a99...d42f',
    iconType: 'pdf',
    summary:
      '190 Jetson Orin Nano edge camera nodes audited at 99.4% optical uptime with 16.4ms average TensorRT inference latency and 1.8% false positive rate.',
  },
  {
    id: 'dossier-3',
    title: 'Emergency Golden Hour Dispatch Compliance (108/112 CAD Integration)',
    subtitle: 'Tri-service medical response • First responder response intervals',
    format: 'CSV + PDF (19.1 MB)',
    recipient: 'Dept of Health & Family Welfare, Odisha',
    status: 'Ready • Signed',
    hash: 'SHA-256: 77cf...408c',
    iconType: 'doc',
    summary:
      '108 ALS/BLS ambulance dispatch audit showing 3.8 min average verification-to-dispatch SLA and 62% sub-3-minute green-wave preempted arrivals.',
  },
  {
    id: 'dossier-4',
    title: 'Traffic Signal Cycle & Adaptive Retiming Efficiency Log',
    subtitle: 'Green split allocations • Queue clear rates • Sensor triggers',
    format: 'JSON / CSV (6.2 MB)',
    recipient: 'Bhubaneswar-Cuttack Police Commissionerate',
    status: 'Ready • Signed',
    hash: 'SHA-256: e10d...aa44',
    iconType: 'json',
    summary:
      'SCATS adaptive signal timing log across NH-16, Janpath, and Cuttack-Puri corridors yielding -14.8% peak delay reduction.',
  },
];

export const DEFAULT_SETTINGS_CONFIG = {
  collisionConfidence: 82,
  debrisRadius: 10.0,
  rainGlareFilter: true,
  forecastHorizon: 'T+15m to T+60m (LSTM-GNN Realtime)',
  autoPreemptGreen: true,
  gatewayMode: 'sandbox',
  cadEndpoint: 'https://cad-gateway.odisha.gov.in/v2/dispatch-stream',
  autoAlert108: true,
  autoNotifyPcr: true,
  transmitVmsDetour: true,
  goldenHourSla: 4.0,
  gisClusterRadius: 250,
  sensorPollingHz: 10,
  rtspBufferSeconds: 15,
};

export const SETTINGS_TABS = [
  { id: 'ai', label: 'Edge AI & Vision Thresholds' },
  { id: 'cad', label: '108/112 CAD & Emergency Dispatch' },
  { id: 'gis', label: 'GIS Map & Sensor Topology' },
  { id: 'rbac', label: 'User Roles & Access Control' },
  { id: 'audit', label: 'Audit Trail & Security Logs' },
];

export const RBAC_OPERATORS = [
  {
    initials: 'RS',
    name: 'Rajesh S.',
    isSelf: true,
    role: 'Chief Operator • Level 4 Root',
    status: 'Active Now',
    tone: 'secondary',
    avatarBg: 'bg-primary/20 text-primary',
  },
  {
    initials: 'PM',
    name: 'Priyanka M.',
    isSelf: false,
    role: 'Traffic Systems Eng • Level 3 ML',
    status: 'ICMC Hub',
    tone: 'neutral',
    avatarBg: 'bg-surface-container-high text-on-surface-variant',
  },
  {
    initials: 'AJ',
    name: 'Insp. A. Jena',
    isSelf: false,
    role: 'Police CAD Coord • Level 2 Preempt',
    status: 'Standby',
    tone: 'tertiary',
    avatarBg: 'bg-surface-container-high text-on-surface-variant',
  },
  {
    initials: 'SM',
    name: 'Dr. S. Mohapatra',
    isSelf: false,
    role: '108 Medical Dispatch • Level 2 Triage',
    status: 'Active',
    tone: 'secondary',
    avatarBg: 'bg-surface-container-high text-on-surface-variant',
  },
];

export const INITIAL_AUDIT_LOGS = [
  {
    id: 'aud-1',
    timestamp: '2026-12-01 14:32:10',
    event: 'Monsoon & Night Glare Preset Applied (Conf: 82%, Radius: 10m)',
    identity: 'Rajesh S.',
    identityTone: 'secondary',
    hash: 'c4f82a...910bc4',
    state: 'Committed',
    stateTone: 'primary',
  },
  {
    id: 'aud-2',
    timestamp: '2026-12-01 14:15:22',
    event: 'Edge AI Model re-calibrated for rain glare (CAM-BBSR-015)',
    identity: 'Rajesh S.',
    identityTone: 'primary',
    hash: '9b4a83e...110e5c',
    state: 'Committed',
    stateTone: 'secondary',
  },
  {
    id: 'aud-3',
    timestamp: '2026-12-01 13:40:05',
    event: 'Green-wave preemption route verified (Unit #14)',
    identity: 'System Auto',
    identityTone: 'neutral',
    hash: '4f2d77a...c812bf',
    state: 'Verified',
    stateTone: 'primary',
  },
  {
    id: 'aud-4',
    timestamp: '2026-12-01 11:22:18',
    event: 'VMS Board Matrix NH-16-KM18 broadcasted',
    identity: 'Rajesh S.',
    identityTone: 'primary',
    hash: 'a78c903...83f09a',
    state: 'Committed',
    stateTone: 'secondary',
  },
  {
    id: 'aud-5',
    timestamp: '2026-12-01 09:00:00',
    event: 'Daily PKI Key Rotation & Cloudflare Tunnel Check',
    identity: 'Security Daemon',
    identityTone: 'neutral',
    hash: 'e33b519...912ab0',
    state: 'Signed',
    stateTone: 'secondary',
  },
];
