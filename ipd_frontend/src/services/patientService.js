<<<<<<< HEAD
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
=======
import { storage } from '../mocks/storage';
import { apiClient } from './apiClient';

export const patientService = {
  async getPatients() {
    await apiClient.mockDelay(150);
    const patients = storage.getPatients();
    const targets = storage.getTargets();
    const assignments = storage.getAssignments();

    // Enrich with computed counters
    return patients.map((patient) => {
      const patientTargets = targets.filter((t) => t.patientId === patient.id);
      const patientAssignments = assignments.filter((a) => a.patientId === patient.id && a.status !== 'COMPLETED');
      return {
        ...patient,
        assignedTargetsCount: patientTargets.length,
        activeExercisesCount: patientAssignments.length,
      };
    });
  },

  async getPatientById(id) {
    await apiClient.mockDelay(120);
    const patients = storage.getPatients();
    const found = patients.find((p) => p.id === id);
    if (!found) throw new Error(`Patient with ID "${id}" not found`);
    return found;
  },

  async createPatient(payload) {
    await apiClient.mockDelay(200);
    const patients = storage.getPatients();
    const newPatient = {
      id: `p-${Date.now()}`,
      name: payload.name.trim(),
      email: payload.email.trim(),
      phone: payload.phone || '',
      status: payload.status || 'Active',
      notes: payload.notes || '',
      createdAt: new Date().toISOString(),
      lastPracticeDate: null,
    };
    const updated = [newPatient, ...patients];
    storage.setPatients(updated);
    return newPatient;
  },

  async updatePatient(id, payload) {
    await apiClient.mockDelay(180);
    const patients = storage.getPatients();
    let updatedPatient = null;
    const updated = patients.map((p) => {
      if (p.id === id) {
        updatedPatient = {
          ...p,
          ...payload,
          id: p.id, // prevent id overwrite
          updatedAt: new Date().toISOString(),
        };
        return updatedPatient;
      }
      return p;
    });
    if (!updatedPatient) throw new Error('Patient not found');
    storage.setPatients(updated);
    return updatedPatient;
  },

  async deletePatient(id) {
    await apiClient.mockDelay(150);
    const patients = storage.getPatients();
    const updated = patients.filter((p) => p.id !== id);
    storage.setPatients(updated);
    return { success: true, id };
  },
};
>>>>>>> aa52cd6be43017eea85b92e3b033bc33873e5cc7
