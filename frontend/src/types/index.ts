export type User = { id: string; email: string; display_name: string; role: string; onboarding_complete: boolean; native_language: string | null; target_language: string | null; proficiency: string | null; learning_goal: string | null; daily_goal_minutes: number; xp: number; streak: number; hearts: number }
export type Course = { id: string; language_code: string; title: string; description: string; level: string; lesson_count: number; completed_lessons: number; progress_percent: number; units?: Unit[] }
export type Unit = { id: string; title: string; position: number; lessons: Lesson[] }
export type Lesson = { id: string; title: string; objective: string; position?: number; prerequisite_lesson_id?: string | null; completed?: boolean; exercises?: Exercise[] }
export type Exercise = { id: string; question: string; exercise_type: string; options: string[]; difficulty: string; topic: string }
