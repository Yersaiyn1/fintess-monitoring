import { Injectable, signal } from '@angular/core';
import { TrainerMemberPlan } from './api/connections-api.service';

@Injectable({ providedIn: 'root' })
export class TrainerCoachingStateService {
  readonly plans = signal<TrainerMemberPlan[]>([]);

  setPlans(plans: TrainerMemberPlan[]): void { this.plans.set(plans); }

  updatePlan(updated: TrainerMemberPlan): void {
    this.plans.update((plans) => plans.map((plan) => plan.plan_id === updated.plan_id ? updated : plan));
  }

  addCompletedSession(planId: number, date: string): void {
    this.plans.update((plans) => plans.map((plan) => plan.plan_id === planId
      ? { ...plan, completed_sessions: [...new Set([...plan.completed_sessions, date])] }
      : plan));
  }
}
