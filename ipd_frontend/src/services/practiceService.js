import { apiClient } from './apiClient';
import { normalizeExercise } from './exerciseService';

export function normalizeDailySet(s) {
  if (!s) return null;
  return {
    id: s.id,
    patientId: s.patient_id ?? s.patientId,
    practiceDate: s.practice_date ?? s.practiceDate,
    title: s.title,
    status: s.status,
    items: (s.items || []).map((item) => ({
      id: item.id,
      practiceSetId: item.practice_set_id ?? item.practiceSetId,
      exerciseId: item.exercise_id ?? item.exerciseId,
      assignmentId: item.assignment_id ?? item.assignmentId ?? null,
      orderIndex: item.order_index ?? item.orderIndex ?? 0,
      targetRepetitions: item.target_repetitions ?? item.targetRepetitions,
      completedRepetitions: item.completed_repetitions ?? item.completedRepetitions ?? 0,
      status: item.status,
      exercise: item.exercise ? normalizeExercise(item.exercise) : null,
    })),
    createdAt: s.created_at ?? s.createdAt,
    updatedAt: s.updated_at ?? s.updatedAt,
  };
}

export const practiceService = {
  async getDailyPracticeSets(patientId = null, practiceDate = null) {
    const query = new URLSearchParams();
    if (patientId) query.set('patient_id', patientId);
    if (practiceDate) query.set('practice_date', practiceDate);
    const qs = query.toString();
    const data = await apiClient.get(`/practice/daily${qs ? `?${qs}` : ''}`);
    const items = Array.isArray(data) ? data : data?.items || [];
    return items.map(normalizeDailySet);
  },

  async createDailyPracticeSet({ patientId, practiceDate, title, items }) {
    const data = await apiClient.post('/practice/daily', {
      patient_id: patientId,
      practice_date: practiceDate,
      title,
      items: items.map((item) => ({
        exercise_id: item.exerciseId ?? item.exercise_id,
        assignment_id: item.assignmentId ?? item.assignment_id ?? null,
        target_repetitions: item.targetRepetitions ?? item.target_repetitions ?? 3,
      })),
    });
    return normalizeDailySet(data);
  },

  async getDailyPracticeSetById(id) {
    const data = await apiClient.get(`/practice/daily/${encodeURIComponent(id)}`);
    return normalizeDailySet(data);
  },

  async recordItemRepetition(setId, itemId) {
    const data = await apiClient.patch(
      `/practice/daily/${encodeURIComponent(setId)}/items/${encodeURIComponent(itemId)}`,
      { increment_repetition: true }
    );
    return normalizeDailySet(data);
  },
};
