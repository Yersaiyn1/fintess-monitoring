import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { describeHttpError } from '../../core/http/error-message';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { ConnectionsApiService, TrainerMemberPlan } from '../../core/services/api/connections-api.service';
import { TrainerCoachingStateService } from '../../core/services/trainer-coaching-state.service';

@Component({
  selector: 'app-trainer-plans-card',
  imports: [DatePipe, TranslatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-plans-card.html',
  styleUrl: './trainer-plans-card.scss',
})
export class TrainerPlansCard {
  private readonly api = inject(ConnectionsApiService);
  private readonly coaching = inject(TrainerCoachingStateService);
  protected readonly plans = this.coaching.plans;
  protected readonly loading = signal(true);
  protected readonly busy = signal<number | null>(null);
  protected readonly error = signal('');
  protected readonly activePlans = computed(() => this.plans().filter((plan) => plan.status === 'active'));
  protected readonly completedCount = computed(() => this.plans().filter((plan) => plan.status === 'completed').length);
  protected readonly weekdays = [
    { key: 'mon', label: 'Mon' }, { key: 'tue', label: 'Tue' }, { key: 'wed', label: 'Wed' },
    { key: 'thu', label: 'Thu' }, { key: 'fri', label: 'Fri' }, { key: 'sat', label: 'Sat' }, { key: 'sun', label: 'Sun' },
  ] as const;

  constructor() { void this.load(); }

  protected async load(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    try { this.coaching.setPlans(await this.api.getMyTrainerPlans()); }
    catch (e) { this.error.set(describeHttpError(e, 'Could not load your training plans.')); }
    finally { this.loading.set(false); }
  }

  protected async complete(plan: TrainerMemberPlan): Promise<void> {
    this.busy.set(plan.plan_id);
    this.error.set('');
    try {
      const completed = await this.api.completeMyTrainerPlan(plan.plan_id);
      const existing = this.plans().find((item) => item.plan_id === completed.plan_id);
      this.coaching.updatePlan(existing ? { ...completed, completed_sessions: existing.completed_sessions } : completed);
    } catch (e) { this.error.set(describeHttpError(e, 'Could not mark this plan complete.')); }
    finally { this.busy.set(null); }
  }

  protected isTodayScheduled(plan: TrainerMemberPlan): boolean {
    return plan.schedule_days.includes(this.weekdays[new Date().getDay() === 0 ? 6 : new Date().getDay() - 1].key);
  }

  protected hasCompletedToday(plan: TrainerMemberPlan): boolean {
    return plan.completed_sessions.includes(this.todayIso());
  }

  protected sessionsThisWeek(plan: TrainerMemberPlan): number {
    const today = new Date();
    const monday = new Date(today.getFullYear(), today.getMonth(), today.getDate());
    monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7));
    const start = this.dateIso(monday);
    return plan.completed_sessions.filter((day) => day >= start && day <= this.todayIso()).length;
  }

  protected sessionPercent(plan: TrainerMemberPlan): number {
    return Math.min(100, Math.round(this.sessionsThisWeek(plan) / Math.max(1, plan.frequency_per_week) * 100));
  }

  protected isScheduledDay(plan: TrainerMemberPlan, day: string): boolean { return plan.schedule_days.includes(day as TrainerMemberPlan['schedule_days'][number]); }
  protected isDayCompletedThisWeek(plan: TrainerMemberPlan, day: string): boolean { return plan.completed_sessions.includes(this.dateForWeekday(day)); }
  protected isToday(day: string): boolean { return this.dateForWeekday(day) === this.todayIso(); }

  protected async completeSession(plan: TrainerMemberPlan): Promise<void> {
    this.busy.set(plan.plan_id);
    this.error.set('');
    try {
      const completion = await this.api.completeMyTrainerPlanSession(plan.plan_id);
      this.coaching.addCompletedSession(plan.plan_id, completion.completed_on);
    } catch (e) { this.error.set(describeHttpError(e, 'Could not log this workout.')); }
    finally { this.busy.set(null); }
  }

  private todayIso(): string { return this.dateIso(new Date()); }
  private dateForWeekday(day: string): string {
    const monday = new Date();
    monday.setHours(0, 0, 0, 0);
    monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7));
    const index = this.weekdays.findIndex((item) => item.key === day);
    monday.setDate(monday.getDate() + index);
    return this.dateIso(monday);
  }
  private dateIso(date: Date): string { return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`; }
}
