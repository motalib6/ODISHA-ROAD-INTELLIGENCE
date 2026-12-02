import React, { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

const DEFAULT_CENTER = [20.36, 85.85];
const DEFAULT_ZOOM = 12;

/**
 * Normalize a coordinate pair or object to Leaflet [lat, lng] order.
 * GeoJSON uses [lng, lat]; in Odisha lat is ~19-22 and lng is ~84-87.
 */
function toLatLng(coord) {
  if (!coord) return null;
  if (Array.isArray(coord) && coord.length >= 2) {
    const a = Number(coord[0]);
    const b = Number(coord[1]);
    if (!Number.isFinite(a) || !Number.isFinite(b)) return null;
    // GeoJSON [lng, lat] has first value > 50 for Odisha longitudes (~85)
    if (Math.abs(a) > 50 && Math.abs(b) <= 50) {
      return [b, a];
    }
    return [a, b];
  }
  if (typeof coord === 'object') {
    const lat = Number(coord.lat ?? coord.latitude);
    const lng = Number(coord.lng ?? coord.lon ?? coord.longitude);
    if (Number.isFinite(lat) && Number.isFinite(lng)) {
      return [lat, lng];
    }
  }
  return null;
}

function extractRouteLatLngs(geometry) {
  if (!geometry) return [];
  const rawCoords = Array.isArray(geometry)
    ? geometry
    : Array.isArray(geometry.coordinates)
    ? geometry.coordinates
    : [];
  return rawCoords.map(toLatLng).filter(Boolean);
}

function createPinIcon(label, bgColor, borderColor) {
  return L.divIcon({
    className: 'custom-route-pin',
    html: `<div style="display:flex;align-items:center;justify-content:center;width:28px;height:28px;border-radius:9999px;background:${bgColor};border:2px solid ${borderColor};color:#050c17;font-weight:700;font-size:11px;font-family:'JetBrains Mono',monospace;box-shadow:0 4px 12px rgba(0,0,0,0.45);">${label}</div>`,
    iconSize: [28, 28],
    iconAnchor: [14, 14],
    popupAnchor: [0, -14],
  });
}

function escapeHtml(text) {
  return String(text ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/**
 * Interactive OpenStreetMap + Leaflet map for Bhubaneswar–Cuttack Smart Route Intelligence.
 */
export default function RouteMap({
  origin,
  destination,
  routes = [],
  selectedRouteId = null,
  pickMode = 'origin',
  onMapClick,
  onSelectRoute,
  showCongestedSegments = true,
  className = 'w-full h-[560px]',
}) {
  const containerRef = useRef(null);
  const mapRef = useRef(null);
  const markersLayerRef = useRef(null);
  const routesLayerRef = useRef(null);
  const segmentsLayerRef = useRef(null);

  const pickModeRef = useRef(pickMode);
  const onMapClickRef = useRef(onMapClick);
  const onSelectRouteRef = useRef(onSelectRoute);

  useEffect(() => {
    pickModeRef.current = pickMode;
  }, [pickMode]);

  useEffect(() => {
    onMapClickRef.current = onMapClick;
  }, [onMapClick]);

  useEffect(() => {
    onSelectRouteRef.current = onSelectRoute;
  }, [onSelectRoute]);

  // Initialize Leaflet map once
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;

    const map = L.map(containerRef.current, {
      center: DEFAULT_CENTER,
      zoom: DEFAULT_ZOOM,
      zoomControl: true,
    });

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
      maxZoom: 19,
    }).addTo(map);

    routesLayerRef.current = L.layerGroup().addTo(map);
    segmentsLayerRef.current = L.layerGroup().addTo(map);
    markersLayerRef.current = L.layerGroup().addTo(map);

    map.on('click', (event) => {
      if (onMapClickRef.current) {
        onMapClickRef.current({
          lat: Number(event.latlng.lat.toFixed(6)),
          lng: Number(event.latlng.lng.toFixed(6)),
          mode: pickModeRef.current,
        });
      }
    });

    mapRef.current = map;

    return () => {
      map.remove();
      mapRef.current = null;
      routesLayerRef.current = null;
      segmentsLayerRef.current = null;
      markersLayerRef.current = null;
    };
  }, []);

  // Update Origin & Destination markers
  useEffect(() => {
    const layer = markersLayerRef.current;
    if (!layer) return;
    layer.clearLayers();

    if (origin && Number.isFinite(Number(origin.lat)) && Number.isFinite(Number(origin.lng))) {
      const marker = L.marker([Number(origin.lat), Number(origin.lng)], {
        icon: createPinIcon('O', '#4cd7f5', '#ffffff'),
      });
      marker.bindPopup(
        `<div style="font-family:Inter,sans-serif;font-size:12px;">
          <strong>Origin</strong>${origin.label ? `: ${escapeHtml(origin.label)}` : ''}<br/>
          <span>${Number(origin.lat).toFixed(5)}, ${Number(origin.lng).toFixed(5)}</span>
        </div>`
      );
      marker.addTo(layer);
    }

    if (
      destination &&
      Number.isFinite(Number(destination.lat)) &&
      Number.isFinite(Number(destination.lng))
    ) {
      const marker = L.marker([Number(destination.lat), Number(destination.lng)], {
        icon: createPinIcon('D', '#10b981', '#ffffff'),
      });
      marker.bindPopup(
        `<div style="font-family:Inter,sans-serif;font-size:12px;">
          <strong>Destination</strong>${destination.label ? `: ${escapeHtml(destination.label)}` : ''}<br/>
          <span>${Number(destination.lat).toFixed(5)}, ${Number(destination.lng).toFixed(5)}</span>
        </div>`
      );
      marker.addTo(layer);
    }
  }, [origin, destination]);

  // Update Route Polylines & High-Congestion Segments
  useEffect(() => {
    const map = mapRef.current;
    const routesLayer = routesLayerRef.current;
    const segmentsLayer = segmentsLayerRef.current;
    if (!map || !routesLayer || !segmentsLayer) return;

    routesLayer.clearLayers();
    segmentsLayer.clearLayers();

    const allBounds = [];

    // Draw non-selected alternatives first so recommended/selected sits on top
    const orderedRoutes = [...routes].sort((a, b) => {
      const aScore = (a.route_id === selectedRouteId ? 2 : 0) + (a.is_recommended ? 1 : 0);
      const bScore = (b.route_id === selectedRouteId ? 2 : 0) + (b.is_recommended ? 1 : 0);
      return aScore - bScore;
    });

    orderedRoutes.forEach((route) => {
      const latlngs = extractRouteLatLngs(route.geometry);
      if (latlngs.length < 2) return;

      latlngs.forEach((pt) => allBounds.push(pt));

      const isSelected = route.route_id === selectedRouteId;
      const isRecommended = Boolean(route.is_recommended);

      const color = isRecommended
        ? isSelected
          ? '#10b981' // emerald
          : '#06b6d4' // cyan
        : isSelected
        ? '#3b82f6' // blue
        : '#64748b'; // slate

      const polyline = L.polyline(latlngs, {
        color,
        weight: isSelected ? 6 : isRecommended ? 5 : 4,
        opacity: isSelected ? 0.95 : isRecommended ? 0.85 : 0.6,
        dashArray: isRecommended ? undefined : '8 6',
      });

      polyline.bindPopup(
        `<div style="font-family:Inter,sans-serif;font-size:12px;min-width:180px;">
          <div style="font-weight:700;margin-bottom:4px;">
            ${escapeHtml(route.name || route.route_id)}
            ${isRecommended ? ' (Recommended)' : ''}
          </div>
          <div>Distance: <strong>${Number(route.distance_km).toFixed(2)} km</strong></div>
          <div>Est. Duration: <strong>${Number(route.estimated_duration_minutes).toFixed(1)} min</strong></div>
          <div>Congestion: <strong>${escapeHtml(route.congestion_level)}</strong> (${route.congested_segments_count ?? 0} segments)</div>
          ${
            route.is_demo_congestion
              ? '<div style="margin-top:4px;color:#b45309;font-weight:700;">DEMO simulated congestion</div>'
              : ''
          }
        </div>`
      );

      polyline.on('click', () => {
        if (onSelectRouteRef.current) {
          onSelectRouteRef.current(route.route_id);
        }
      });

      polyline.addTo(routesLayer);

      // Highlight high-congestion segments with red/amber overlays and popups
      if (showCongestedSegments && Array.isArray(route.congested_segments)) {
        route.congested_segments.forEach((seg) => {
          const start = toLatLng(seg.start_coord);
          const end = toLatLng(seg.end_coord);
          if (!start || !end) return;

          const level = String(seg.congestion_level || '').toUpperCase();
          const segColor = level === 'HIGH' ? '#ef4444' : '#f59e0b';

          const segLine = L.polyline([start, end], {
            color: segColor,
            weight: isSelected ? 8 : 5,
            opacity: isSelected ? 0.95 : 0.65,
          });

          segLine.bindPopup(
            `<div style="font-family:Inter,sans-serif;font-size:12px;min-width:190px;">
              <div style="font-weight:700;color:${segColor};margin-bottom:2px;">
                ${escapeHtml(level || 'CONGESTED')} Congestion Segment
              </div>
              <div>Route: ${escapeHtml(route.route_id)}</div>
              <div>${escapeHtml(seg.reason || 'Traffic bottleneck detected')}</div>
              ${
                seg.is_demo
                  ? '<div style="margin-top:4px;color:#b45309;font-weight:700;">DEMO simulated value</div>'
                  : ''
              }
            </div>`
          );

          segLine.addTo(segmentsLayer);
        });
      }
    });

    if (allBounds.length >= 2) {
      map.fitBounds(L.latLngBounds(allBounds), { padding: [40, 40], maxZoom: 15 });
    }
  }, [routes, selectedRouteId, showCongestedSegments]);

  return (
    <div
      ref={containerRef}
      className={`${className} rounded-xl overflow-hidden z-0`}
      style={{ cursor: pickMode ? 'crosshair' : 'grab' }}
      aria-label="Bhubaneswar-Cuttack OpenStreetMap Route Intelligence Map"
    />
  );
}
