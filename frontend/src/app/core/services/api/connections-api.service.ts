import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { API_BASE_URL } from '../../config/api.config';

export interface TrainerSummary {
  trainer_id: number;
  full_name: string;
  training_focus: string | null;
}

export interface PendingTrainerRequest {
  request_id: number;
  trainer: TrainerSummary;
  requested_at: string;
}

export interface ActiveTrainerConnection {
  trainer: TrainerSummary;
  access_start: string;
  access_end: string;
}

export interface MemberConnectionOverview {
  available_trainers: TrainerSummary[];
  pending_requests: PendingTrainerRequest[];
  active_trainers: ActiveTrainerConnection[];
}

export interface PendingMemberRequest {
  request_id: number;
  user_id: number;
  full_name: string;
  requested_at: string;
}

export interface ActiveMemberConnection {
  user_id: number;
  full_name: string;
  email: string;
  access_start: string;
  access_end: string;
}

export interface TrainerMemberConnections {
  pending_requests: PendingMemberRequest[];
  active_members: ActiveMemberConnection[];
}

export interface MemberProgressDay {
  date: string;
  steps: number;
  calories_kcal: number;
  average_heart_rate: number | null;
  reading_count: number;
  workouts_count: number;
  workout_steps: number;
  workout_calories_kcal: number;
  workout_distance_km: number;
}

export interface MemberLatestReading {
  date_time: string;
  heart_rate_bpm: number | null;
  steps: number | null;
  calories_kcal: number | null;
}

export interface TrainerMemberProgress {
  user_id: number;
  full_name: string;
  email: string;
  days: number;
  total_steps: number;
  total_calories_kcal: number;
  average_heart_rate: number | null;
  readings_count: number;
  workouts_count: number;
  workout_steps: number;
  workout_calories_kcal: number;
  workout_distance_km: number;
  daily: MemberProgressDay[];
  latest_reading: MemberLatestReading | null;
}

export interface ConnectionActionResponse {
  status: string;
  message: string;
}

export interface TrainerMemberComment {
  comment_id: number;
  user_id: number;
  trainer_id: number;
  trainer_name: string;
  comment_text: string;
  created_at: string;
}

export interface TrainerMemberPlan {
  plan_id: number;
  user_id: number;
  trainer_id: number;
  trainer_name: string;
  title: string;
  description: string;
  frequency_per_week: number;
  schedule_days: PlanWeekday[];
  completed_sessions: string[];
  exercises: TrainerPlanExercise[];
  target_date: string | null;
  status: 'active' | 'completed';
  created_at: string;
  completed_at: string | null;
}

export type PlanWeekday = 'mon' | 'tue' | 'wed' | 'thu' | 'fri' | 'sat' | 'sun';
export type TrainerTaskCategory = 'workout' | 'nutrition' | 'recovery' | 'measurement' | 'general';

export interface TrainerMemberPlanCompletion {
  plan_id: number;
  completed_on: string;
}

export interface TrainerPlanExercise {
  name: string;
  sets: number;
  reps: string;
  rest_seconds: number;
}

export interface TrainerMemberTask {
  task_id: number;
  user_id: number;
  trainer_id: number;
  trainer_name: string;
  title: string;
  description: string;
  due_date: string | null;
  priority: 'low' | 'normal' | 'high';
  category: TrainerTaskCategory;
  status: 'active' | 'completed';
  created_at: string;
  completed_at: string | null;
}

@Injectable({ providedIn: 'root' })
export class ConnectionsApiService {
  private readonly http = inject(HttpClient);
  private readonly base = inject(API_BASE_URL);

  getMemberConnections(): Promise<MemberConnectionOverview> {
    return firstValueFrom(this.http.get<MemberConnectionOverview>(`${this.base}/connections`));
  }

  requestTrainer(trainerId: number): Promise<ConnectionActionResponse> {
    return firstValueFrom(this.http.post<ConnectionActionResponse>(`${this.base}/connections/requests`, { trainer_id: trainerId }));
  }

  cancelRequest(requestId: number): Promise<ConnectionActionResponse> {
    return firstValueFrom(this.http.delete<ConnectionActionResponse>(`${this.base}/connections/requests/${requestId}`));
  }

  disconnectFromTrainer(trainerId: number): Promise<ConnectionActionResponse> {
    return firstValueFrom(this.http.delete<ConnectionActionResponse>(`${this.base}/connections/${trainerId}`));
  }

  getTrainerConnections(): Promise<TrainerMemberConnections> {
    return firstValueFrom(this.http.get<TrainerMemberConnections>(`${this.base}/trainer/connections`));
  }

  getMemberProgress(userId: number, days: 7 | 30): Promise<TrainerMemberProgress> {
    return firstValueFrom(this.http.get<TrainerMemberProgress>(
      `${this.base}/trainer/members/${userId}/progress`, { params: { days } },
    ));
  }

  getTrainerMemberComments(userId: number): Promise<TrainerMemberComment[]> {
    return firstValueFrom(this.http.get<TrainerMemberComment[]>(`${this.base}/trainer/members/${userId}/comments`));
  }

  addTrainerMemberComment(userId: number, commentText: string): Promise<TrainerMemberComment> {
    return firstValueFrom(this.http.post<TrainerMemberComment>(`${this.base}/trainer/members/${userId}/comments`, { comment_text: commentText }));
  }

  getTrainerMemberPlans(userId: number): Promise<TrainerMemberPlan[]> {
    return firstValueFrom(this.http.get<TrainerMemberPlan[]>(`${this.base}/trainer/members/${userId}/plans`));
  }

  createTrainerMemberPlan(userId: number, payload: { title: string; description: string; target_date: string | null; frequency_per_week: number; schedule_days: PlanWeekday[]; exercises: TrainerPlanExercise[] }): Promise<TrainerMemberPlan> {
    return firstValueFrom(this.http.post<TrainerMemberPlan>(`${this.base}/trainer/members/${userId}/plans`, payload));
  }

  completeTrainerMemberPlanSession(userId: number, planId: number): Promise<TrainerMemberPlanCompletion> {
    return firstValueFrom(this.http.post<TrainerMemberPlanCompletion>(`${this.base}/trainer/members/${userId}/plans/${planId}/sessions/complete`, {}));
  }

  deleteTrainerMemberPlan(userId: number, planId: number): Promise<ConnectionActionResponse> {
    return firstValueFrom(this.http.delete<ConnectionActionResponse>(`${this.base}/trainer/members/${userId}/plans/${planId}`));
  }

  getMyTrainerPlans(): Promise<TrainerMemberPlan[]> {
    return firstValueFrom(this.http.get<TrainerMemberPlan[]>(`${this.base}/connections/plans`));
  }

  completeMyTrainerPlan(planId: number): Promise<TrainerMemberPlan> {
    return firstValueFrom(this.http.post<TrainerMemberPlan>(`${this.base}/connections/plans/${planId}/complete`, {}));
  }

  getTrainerMemberTasks(userId: number): Promise<TrainerMemberTask[]> {
    return firstValueFrom(this.http.get<TrainerMemberTask[]>(`${this.base}/trainer/members/${userId}/tasks`));
  }

  createTrainerMemberTask(userId: number, payload: { title: string; description: string; due_date: string | null; priority: TrainerMemberTask['priority']; category: TrainerTaskCategory }): Promise<TrainerMemberTask> {
    return firstValueFrom(this.http.post<TrainerMemberTask>(`${this.base}/trainer/members/${userId}/tasks`, payload));
  }

  deleteTrainerMemberTask(userId: number, taskId: number): Promise<ConnectionActionResponse> {
    return firstValueFrom(this.http.delete<ConnectionActionResponse>(`${this.base}/trainer/members/${userId}/tasks/${taskId}`));
  }

  getMyTrainerTasks(): Promise<TrainerMemberTask[]> {
    return firstValueFrom(this.http.get<TrainerMemberTask[]>(`${this.base}/connections/tasks`));
  }

  completeMyTrainerTask(taskId: number): Promise<TrainerMemberTask> {
    return firstValueFrom(this.http.post<TrainerMemberTask>(`${this.base}/connections/tasks/${taskId}/complete`, {}));
  }

  completeMyTrainerPlanSession(planId: number): Promise<TrainerMemberPlanCompletion> {
    return firstValueFrom(this.http.post<TrainerMemberPlanCompletion>(`${this.base}/connections/plans/${planId}/sessions/complete`, {}));
  }

  getMyTrainerComments(): Promise<TrainerMemberComment[]> {
    return firstValueFrom(this.http.get<TrainerMemberComment[]>(`${this.base}/connections/comments`));
  }

  reviewRequest(requestId: number, decision: 'accept' | 'decline'): Promise<ConnectionActionResponse> {
    return firstValueFrom(this.http.post<ConnectionActionResponse>(
      `${this.base}/trainer/connections/requests/${requestId}/decision`, { decision },
    ));
  }

  disconnectMember(userId: number): Promise<ConnectionActionResponse> {
    return firstValueFrom(this.http.delete<ConnectionActionResponse>(`${this.base}/trainer/connections/${userId}`));
  }
}
