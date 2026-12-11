import { apiClient } from './apiClient';

function formatDifficulty(value) {
  if (!value) return 'Beginner';
  const upper = String(value).toUpperCase();
  if (upper === 'BEGINNER') return 'Beginner';
  if (upper === 'INTERMEDIATE') return 'Intermediate';
  if (upper === 'ADVANCED') return 'Advanced';
  return value;
}

export function normalizeExercise(ex) {
  if (!ex) return null;
  const content = ex.content && typeof ex.content === 'object' ? { ...ex.content } : {};
  if (!content.prompt && Array.isArray(content.items) && content.items.length > 0) {
    content.prompt = content.items.join(', ');
  }
  if (!content.exampleWords && Array.isArray(content.items)) {
    content.exampleWords = content.items;
  }
  return {
    id: ex.id,
    targetId: ex.target_id ?? ex.targetId ?? null,
    patientId: ex.patient_id ?? ex.patientId ?? null,
    targetSound: ex.target_sound ?? ex.targetSound ?? null,
    title: ex.title,
    instructions: ex.instructions,
    type: ex.exercise_type ?? ex.type,
    exerciseType: ex.exercise_type ?? ex.type,
    difficulty: formatDifficulty(ex.difficulty),
    level: ex.level,
    content,
    generationSource: ex.generation_source ?? ex.generationSource ?? 'MANUAL',
    status: ex.status,
    isLibrary: Boolean(ex.is_library ?? ex.isLibrary),
    approvedAt: ex.approved_at ?? ex.approvedAt ?? null,
    rejectedAt: ex.rejected_at ?? ex.rejectedAt ?? null,
    rejectionReason: ex.rejection_reason ?? ex.rejectionReason ?? null,
    createdAt: ex.created_at ?? ex.createdAt,
    updatedAt: ex.updated_at ?? ex.updatedAt,
  };
}

export const exerciseService = {
  async getExercisesByPatient(patientId, options = {}) {
    const query = new URLSearchParams({ patient_id: patientId });
    if (options.isLibrary !== undefined) query.set('is_library', String(options.isLibrary));
    if (options.status) query.set('status', options.status);
    const data = await apiClient.get(`/exercises?${query.toString()}`);
    const items = Array.isArray(data) ? data : data?.items || [];
    return items.map(normalizeExercise);
  },

  async getAllExercises(filters = {}) {
    const query = new URLSearchParams();
    if (filters.sound) query.set('sound', filters.sound);
    if (filters.targetId) query.set('target_id', filters.targetId);
    if (filters.patientId) query.set('patient_id', filters.patientId);
    if (filters.exerciseType) query.set('exercise_type', filters.exerciseType);
    if (filters.difficulty) query.set('difficulty', filters.difficulty);
    if (filters.level) query.set('level', filters.level);
    if (filters.status) query.set('status', filters.status);
    if (filters.isLibrary !== undefined) query.set('is_library', String(filters.isLibrary));
    if (filters.search) query.set('search', filters.search);
    const qs = query.toString();
    const data = await apiClient.get(`/exercises${qs ? `?${qs}` : ''}`);
    const items = Array.isArray(data) ? data : data?.items || [];
    return items.map(normalizeExercise);
  },

  async getExerciseById(id) {
    const data = await apiClient.get(`/exercises/${encodeURIComponent(id)}`);
    return normalizeExercise(data);
  },

  async createExercise(payload) {
    const data = await apiClient.post('/exercises', {
      target_id: payload.targetId ?? payload.target_id ?? null,
      target_sound: payload.targetSound ?? payload.target_sound ?? null,
      title: payload.title,
      instructions: payload.instructions,
      exercise_type: payload.type ?? payload.exerciseType ?? payload.exercise_type ?? 'REPETITION',
      difficulty: (payload.difficulty || 'BEGINNER').toUpperCase(),
      level: payload.level || 'WORD',
      content: payload.content || {},
      is_library: Boolean(payload.isLibrary ?? payload.is_library ?? false),
    });
    return normalizeExercise(data);
  },

  async generateExercises(config) {
    const {
      target,
      practiceLevel,
      difficulty,
      exerciseType,
      count = 2,
      exampleWords,
      therapistInstructions,
    } = config;
    const cleanExamples = Array.isArray(exampleWords)
      ? exampleWords
      : (exampleWords || '')
          .split(',')
          .map((w) => w.trim())
          .filter(Boolean);

    const data = await apiClient.post('/exercises/generate', {
      target_id: target?.id || config.targetId || null,
      target_value: target?.value || config.targetValue || '',
      target_type: target?.type || config.targetType || 'SOUND',
      level: practiceLevel || config.level || 'WORD',
      difficulty: (difficulty || 'INTERMEDIATE').toUpperCase(),
      exercise_type: exerciseType || 'WORD_REPETITION',
      count,
      example_words: cleanExamples,
      therapist_instructions: therapistInstructions || config.customNotes || '',
    });
    const items = data?.exercises || [];
    return {
      exercises: items.map(normalizeExercise),
      skippedDuplicates: data?.skipped_duplicates || 0,
    };
  },

  async updateExercise(id, payload) {
    const body = {};
    if (payload.title !== undefined) body.title = payload.title;
    if (payload.instructions !== undefined) body.instructions = payload.instructions;
    if (payload.type !== undefined || payload.exerciseType !== undefined) {
      body.exercise_type = payload.type ?? payload.exerciseType;
    }
    if (payload.difficulty !== undefined) body.difficulty = String(payload.difficulty).toUpperCase();
    if (payload.level !== undefined) body.level = payload.level;
    if (payload.content !== undefined) body.content = payload.content;
    const data = await apiClient.put(`/exercises/${encodeURIComponent(id)}`, body);
    return normalizeExercise(data);
  },

  async approveExercise(id) {
    const data = await apiClient.patch(`/exercises/${encodeURIComponent(id)}/approve`);
    return normalizeExercise(data);
  },

  async rejectExercise(id, reason = '') {
    const data = await apiClient.patch(`/exercises/${encodeURIComponent(id)}/reject`, { reason });
    return normalizeExercise(data);
  },

  async deleteExercise(id) {
    return apiClient.delete(`/exercises/${encodeURIComponent(id)}`);
  },
};
