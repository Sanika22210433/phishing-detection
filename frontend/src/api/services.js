/**
 * api/services.js
 * All API call functions used by the app.
 */

import client from './client'

// ── Auth ──────────────────────────────────────────────────────────────────
export const authAPI = {
  register:       (data)          => client.post('/auth/register', data),
  login:          (data)          => client.post('/auth/login', data),
  me:             ()              => client.get('/auth/me'),
  changePassword: (data)          => client.put('/auth/change-password', data),
}

// ── Scan ──────────────────────────────────────────────────────────────────
export const scanAPI = {
  scan:     (inputData, inputType) => client.post('/scan', { input_data: inputData, input_type: inputType }),
  history:  (params = {})          => client.get('/history', { params }),
  getScan:  (id)                   => client.get(`/history/${id}`),
  deleteScan: (id)                 => client.delete(`/history/${id}`),
  myStats:  ()                     => client.get('/my-stats'),
}

// ── Admin ─────────────────────────────────────────────────────────────────
export const adminAPI = {
  allScans:     (params = {})       => client.get('/admin/scans',     { params }),
  allUsers:     (params = {})       => client.get('/admin/users',     { params }),
  toggleUser:   (userId)            => client.put(`/admin/users/${userId}/toggle`),
  updateAlert:  (alertId, data)     => client.put(`/admin/alerts/${alertId}`, data),
  stats:        ()                  => client.get('/admin/stats'),
}
