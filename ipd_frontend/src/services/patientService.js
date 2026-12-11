import { apiClient } from './apiClient';

export function normalizePatient(p) {
  if (!p) return null;
  return {
    id: p.id,
    therapistId: p.therapist_id ?? p.therapistId,
    userId: p.user_id ?? p.userId ?? null,
    name: p.name,
    email: p.email,
    phone: p.phone || '',
    status: p.status || 'Active',
    notes: p.notes || '',
    lastPracticeDate: p.last_practice_date ?? p.lastPracticeDate ?? null,
    isArchived: Boolean(p.is_archived ?? p.isArchived),
    assignedTargetsCount: p.assigned_targets_count ?? p.assignedTargetsCount ?? 0,
    activeExercisesCount: p.active_exercises_count ?? p.activeExercisesCount ?? 0,
    createdAt: p.created_at ?? p.createdAt,
    updatedAt: p.updated_at ?? p.updatedAt,
  };
}

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export const patientService = {
  async resolvePatientId(candidateId) {
    if (candidateId && UUID_RE.test(candidateId)) {
      return candidateId;
    }
    const patients = await this.getPatients();
    if (patients.some((p) => p.id === candidateId)) {
      return candidateId;
    }
    if (patients.length > 0) {
      try {
        localStorage.setItem('adaptsynthetix_active_patient_id', patients[0].id);
        window.dispatchEvent(new Event('adaptsynthetix:change'));
      } catch {
        // Ignore storage write errors
      }
      return patients[0].id;
    }
    return candidateId;
  },

  async getPatients(params = {}) {
    const query = new URLSearchParams();
    if (params.status) query.set('status', params.status);
    if (params.search) query.set('search', params.search);
    if (params.limit) query.set('limit', String(params.limit));
    const qs = query.toString();
    const data = await apiClient.get(`/patients${qs ? `?${qs}` : ''}`);
    const items = Array.isArray(data) ? data : data?.items || [];
    return items.map(normalizePatient);
  },

  async getPatientById(id) {
    const data = await apiClient.get(`/patients/${encodeURIComponent(id)}`);
    return normalizePatient(data);
  },

  async createPatient(payload) {
    const data = await apiClient.post('/patients', {
      name: payload.name.trim(),
      email: payload.email.trim(),
      phone: payload.phone || '',
      status: payload.status || 'Active',
      notes: payload.notes || '',
    });
    window.dispatchEvent(new Event('adaptsynthetix:change'));
    return normalizePatient(data);
  },

  async updatePatient(id, payload) {
    const body = {};
    if (payload.name !== undefined) body.name = payload.name.trim();
    if (payload.email !== undefined) body.email = payload.email.trim();
    if (payload.phone !== undefined) body.phone = payload.phone;
    if (payload.status !== undefined) body.status = payload.status;
    if (payload.notes !== undefined) body.notes = payload.notes;
    const data = await apiClient.put(`/patients/${encodeURIComponent(id)}`, body);
    window.dispatchEvent(new Event('adaptsynthetix:change'));
    return normalizePatient(data);
  },

  async deletePatient(id) {
    const data = await apiClient.delete(`/patients/${encodeURIComponent(id)}`);
    window.dispatchEvent(new Event('adaptsynthetix:change'));
    return data;
  },
};
