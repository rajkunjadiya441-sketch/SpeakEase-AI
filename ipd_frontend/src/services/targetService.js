import { apiClient } from './apiClient';

export function normalizeTarget(t) {
  if (!t) return null;
  return {
    id: t.id,
    patientId: t.patient_id ?? t.patientId,
    type: t.target_type ?? t.type,
    value: t.target_value ?? t.value,
    language: t.language || 'English (US)',
    difficulty: t.difficulty || 'Beginner',
    soundDescription: t.description ?? t.soundDescription ?? '',
    examples: Array.isArray(t.examples) ? t.examples : [],
    relatedPhrases: t.related_phrases ?? t.relatedPhrases ?? '',
    context: t.context || '',
    notes: t.notes || '',
    createdAt: t.created_at ?? t.createdAt,
    updatedAt: t.updated_at ?? t.updatedAt,
  };
}

function toTargetPayload(payload) {
  const examples = Array.isArray(payload.examples)
    ? payload.examples
    : (payload.examples || '')
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);

  return {
    patient_id: payload.patientId ?? payload.patient_id,
    target_type: payload.type ?? payload.target_type,
    target_value: (payload.value ?? payload.target_value ?? '').trim(),
    language: payload.language || 'English (US)',
    difficulty: payload.difficulty || 'Beginner',
    description: payload.soundDescription ?? payload.description ?? '',
    examples,
    related_phrases: payload.relatedPhrases ?? payload.related_phrases ?? '',
    context: payload.context || '',
    notes: payload.notes || '',
  };
}

export const targetService = {
  async getTargetsByPatient(patientId) {
    const data = await apiClient.get(`/targets?patient_id=${encodeURIComponent(patientId)}`);
    const items = Array.isArray(data) ? data : data?.items || [];
    return items.map(normalizeTarget);
  },

  async getAllTargets(params = {}) {
    const query = new URLSearchParams();
    if (params.patientId) query.set('patient_id', params.patientId);
    if (params.targetType) query.set('target_type', params.targetType);
    const qs = query.toString();
    const data = await apiClient.get(`/targets${qs ? `?${qs}` : ''}`);
    const items = Array.isArray(data) ? data : data?.items || [];
    return items.map(normalizeTarget);
  },

  async getTargetById(id) {
    const data = await apiClient.get(`/targets/${encodeURIComponent(id)}`);
    return normalizeTarget(data);
  },

  async createTarget(payload) {
    const body = toTargetPayload(payload);
    if (!body.target_value || !body.patient_id) {
      throw new Error('Select a patient and enter a target value.');
    }
    const data = await apiClient.post('/targets', body);
    return normalizeTarget(data);
  },

  async updateTarget(id, payload) {
    const body = toTargetPayload(payload);
    delete body.patient_id;
    const data = await apiClient.put(`/targets/${encodeURIComponent(id)}`, body);
    return normalizeTarget(data);
  },

  async deleteTarget(id) {
    return apiClient.delete(`/targets/${encodeURIComponent(id)}`);
  },
};
