import { apiClient } from './apiClient';
import { normalizeExercise } from './exerciseService';
import { normalizeTarget } from './targetService';

export function normalizeAssignment(a) {
  if (!a) return null;
  return {
    id: a.id,
    patientId: a.patient_id ?? a.patientId,
    exerciseId: a.exercise_id ?? a.exerciseId,
    assignedByUserId: a.assigned_by_user_id ?? a.assignedByUserId ?? null,
    assignedAt: a.assigned_at ?? a.assignedAt,
    dueDate: a.due_date ?? a.dueDate ?? null,
    repetitions: a.repetitions,
    completedRepetitions: a.completed_repetitions ?? a.completedRepetitions ?? 0,
    status: a.status,
    exercise: a.exercise ? normalizeExercise(a.exercise) : null,
    target: a.target ? normalizeTarget(a.target) : null,
    createdAt: a.created_at ?? a.createdAt,
    updatedAt: a.updated_at ?? a.updatedAt,
  };
}

export const assignmentService = {
  async getAssignmentsByPatient(patientId) {
    const data = await apiClient.get(`/assignments?patient_id=${encodeURIComponent(patientId)}`);
    const items = Array.isArray(data) ? data : data?.items || [];
    return items.map(normalizeAssignment);
  },

  async getAllAssignments() {
    const data = await apiClient.get('/assignments');
    const items = Array.isArray(data) ? data : data?.items || [];
    return items.map(normalizeAssignment);
  },

  async getAssignmentById(id) {
    const data = await apiClient.get(`/assignments/${encodeURIComponent(id)}`);
    return normalizeAssignment(data);
  },

  async assignExercises({ patientId, exerciseIds, dueDate, repetitions = 3 }) {
    if (!patientId) throw new Error('Select a valid patient.');
    if (!Array.isArray(exerciseIds) || !exerciseIds.length) {
      throw new Error('Select at least one approved exercise.');
    }
    const reps = Number(repetitions);
    if (!Number.isInteger(reps) || reps < 1 || reps > 50) {
      throw new Error('Repetitions must be a whole number from 1 to 50.');
    }
    if (dueDate && (!Number.isFinite(Date.parse(dueDate)) || new Date(dueDate).getTime() < new Date().setHours(0, 0, 0, 0))) {
      throw new Error('Choose a valid due date today or later.');
    }

    const created = [];
    for (const exerciseId of exerciseIds) {
      const data = await apiClient.post('/assignments', {
        patient_id: patientId,
        exercise_id: exerciseId,
        due_date: dueDate || null,
        repetitions: reps,
      });
      created.push(normalizeAssignment(data));
    }
    return created;
  },

  async recordPracticeAttempt(assignmentId) {
    const data = await apiClient.put(`/assignments/${encodeURIComponent(assignmentId)}`, {
      increment_repetition: true,
    });
    return normalizeAssignment(data);
  },
};
