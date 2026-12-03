import { DailyActivity } from '../../models/activity.model';

export interface GoalTargets {
  daily_step_target: number;
  weekly_workout_target: number;
  weekly_minute_target: number;
}

export interface DashboardResponse {
  user_id: number;
  goals: GoalTargets;
  week: DailyActivity[];
}

