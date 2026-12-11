import data from './example.json';
import type { ExampleKind } from './examples';
import type { DisplayScenario, Plan, Result } from './model';

export const classroomExamples = data as Record<ExampleKind, { plan: Plan; scenarios: DisplayScenario[]; results: Result[] }>;
