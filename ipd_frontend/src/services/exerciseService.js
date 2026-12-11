<<<<<<< HEAD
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
=======
import { storage } from '../mocks/storage';
import { apiClient } from './apiClient';

export const exerciseService = {
  async getExercisesByPatient(patientId) {
    await apiClient.mockDelay(140);
    const exercises = storage.getExercises();
    return exercises.filter((e) => e.patientId === patientId);
  },

  async getAllExercises() {
    await apiClient.mockDelay(140);
    return storage.getExercises();
  },

  async getExerciseById(id) {
    await apiClient.mockDelay(100);
    const exercises = storage.getExercises();
    const found = exercises.find((e) => e.id === id);
    if (!found) throw new Error(`Exercise ${id} not found`);
    return found;
  },

  async createExercise(payload) {
    await apiClient.mockDelay(180);
    const exercises = storage.getExercises();
    const newEx = {
      id: `ex-${Date.now()}`,
      patientId: payload.patientId,
      targetId: payload.targetId,
      title: payload.title,
      instructions: payload.instructions,
      type: payload.type || 'REPETITION',
      difficulty: payload.difficulty || 'Beginner',
      level: payload.level || 'Single Word Practice',
      content: payload.content || {},
      status: payload.status || 'DRAFT',
      createdAt: new Date().toISOString(),
    };
    const updated = [newEx, ...exercises];
    storage.setExercises(updated);
    return newEx;
  },

  /**
   * Mock generation logic preparing UI for future LLM API integration.
   * Generates tailored exercises according to target type, level, and parameters.
   */
  async generateMockExercises(config) {
    await apiClient.mockDelay(600); // simulate thoughtful generation delay
    const { target, practiceLevel, difficulty, exerciseType, exampleWords } = config;
    const targetVal = target?.value || 'Target';
    const targetType = target?.type || 'WORD';

    const cleanExamples = Array.isArray(exampleWords)
      ? exampleWords
      : (exampleWords || '').split(',').map((w) => w.trim()).filter(Boolean);

    const firstEx = cleanExamples[0] || (targetType === 'SOUND' ? 'ship' : targetVal);
    const secondEx = cleanExamples[1] || 'shore';

    const generated = [
      {
        id: `gen-${Date.now()}-1`,
        patientId: target?.patientId || '',
        targetId: target?.id || '',
        title: `${practiceLevel || 'Target Practice'}: ${targetVal}`,
        instructions: `Listen carefully to the reference articulation. Breathe comfortably, align your speech articulators, and speak clearly.`,
        type: exerciseType || 'REPETITION',
        difficulty: difficulty || 'Beginner',
        level: practiceLevel || 'Single Word Practice',
        content: {
          prompt: targetType === 'SOUND' ? `${targetVal} ... ${firstEx}` : targetVal,
          phonetic: targetType === 'SOUND' ? targetVal : `/${targetVal.toLowerCase()}/`,
          exampleWords: cleanExamples.length > 0 ? cleanExamples : [firstEx, secondEx, 'sample'],
          referenceSentence: `Focus on clarity and steady breath while saying "${firstEx}".`,
        },
        status: 'DRAFT',
      },
      {
        id: `gen-${Date.now()}-2`,
        patientId: target?.patientId || '',
        targetId: target?.id || '',
        title: `Contrast & Fluency: "${firstEx}" in Context`,
        instructions: `Maintain consistent vocal pace. Contrast the focus sound with surrounding vowel transitions.`,
        type: 'REPETITION',
        difficulty: difficulty || 'Beginner',
        level: practiceLevel || 'Short Phrase Context',
        content: {
          prompt: `The ${firstEx} is ready`,
          phonetic: `/ðə ${firstEx.toLowerCase()} ɪz ˈrɛdi/`,
          exampleWords: [firstEx, 'ready', 'steady'],
          referenceSentence: `Say the entire phrase naturally without pausing before "${firstEx}".`,
        },
        status: 'DRAFT',
      },
    ];

    // If everyday use or sentence level, add conversational scenario
    if (targetType === 'EVERYDAY_USE' || practiceLevel?.includes('Sentence') || practiceLevel?.includes('Everyday')) {
      generated.push({
        id: `gen-${Date.now()}-3`,
        patientId: target?.patientId || '',
        targetId: target?.id || '',
        title: `Everyday Application: ${targetVal}`,
        instructions: `Imagine a friendly daily interaction. Use clear voice projection and supportive cadence.`,
        type: 'ROLE_PLAY',
        difficulty: difficulty || 'Intermediate',
        level: 'Everyday Conversation',
        content: {
          prompt: `Excuse me, could you help me with ${firstEx}? Thank you!`,
          phonetic: 'Conversational cadence',
          exampleWords: [firstEx, 'please', 'thank you'],
          referenceSentence: `Speak in a pleasant, natural tone as if talking to a friendly clerk.`,
        },
        status: 'DRAFT',
      });
    }

    return generated;
  },

  async updateExercise(id, payload) {
    await apiClient.mockDelay(150);
    const exercises = storage.getExercises();
    let updatedEx = null;
    const updated = exercises.map((e) => {
      if (e.id === id) {
        updatedEx = {
          ...e,
          ...payload,
          id: e.id,
          updatedAt: new Date().toISOString(),
        };
        return updatedEx;
      }
      return e;
    });
    if (!updatedEx) throw new Error('Exercise not found');
    storage.setExercises(updated);
    return updatedEx;
  },

  async approveExercise(id) {
    return this.updateExercise(id, { status: 'APPROVED' });
  },

  async deleteExercise(id) {
    await apiClient.mockDelay(150);
    const exercises = storage.getExercises();
    const updated = exercises.filter((e) => e.id !== id);
    storage.setExercises(updated);
    return { success: true, id };
  },
};
>>>>>>> aa52cd6be43017eea85b92e3b033bc33873e5cc7
