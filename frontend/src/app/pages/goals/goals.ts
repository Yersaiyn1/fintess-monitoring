import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { DecimalPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { firstValueFrom } from 'rxjs';
import { DashboardDataService } from '../../core/services/dashboard-data.service';
import { DashboardApiService } from '../../core/services/api/dashboard-api.service';
import { GoalTargets } from '../../core/services/api/dashboard-response.model';
import { AnalyticsApiService } from '../../core/services/api/analytics-api.service';
import { Analytics } from '../../core/models/workout.model';
import { Achievements } from './achievements';
import { ProgressRing } from '../../shared/progress-ring/progress-ring';
import { TranslatePipe } from '../../core/i18n/translate.pipe';

interface Goal { id: string; key: keyof GoalTargets; label: string; unit: string; target: number }
const DEFAULT_GOALS: Goal[] = [
  { id: 'steps', key: 'daily_step_target', label: 'Daily steps', unit: 'steps', target: 10000 },
  { id: 'workouts', key: 'weekly_workout_target', label: 'Weekly workouts', unit: 'workouts', target: 4 },
  { id: 'minutes', key: 'weekly_minute_target', label: 'Weekly active minutes', unit: 'minutes', target: 150 },
];

@Component({
  selector: 'app-goals',
  imports: [DecimalPipe, FormsModule, ProgressRing, TranslatePipe, Achievements],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './goals.html',
  styleUrl: './goals.scss',
})
export class Goals {
  private readonly dashboard = inject(DashboardDataService);
  private readonly analyticsApi = inject(AnalyticsApiService);
  private readonly goalsApi = inject(DashboardApiService);
  protected readonly goals = signal<Goal[]>(DEFAULT_GOALS.map((goal) => ({ ...goal })));
  protected readonly draft = signal<Goal[]>([]);
  protected readonly targetsLoading = signal(true);
  protected readonly saving = signal(false);
  protected readonly saveError = signal('');
  protected readonly legacyTargets = this.readLegacyTargets();
  protected readonly analytics = signal<Analytics | null>(null);
  protected readonly week = this.dashboard.week;
  protected readonly todaySteps = this.dashboard.today;
  protected readonly dashboardError = this.dashboard.error;
  protected readonly weeklyMinutes = computed(() => this.analytics()?.totals.durationMin ?? 0);
  protected readonly weeklyWorkouts = computed(() => this.analytics()?.totals.workouts ?? 0);
  protected busy = signal(true);
  protected analyticsFailed = signal(false);
  protected readonly saved = signal(false);

  constructor() {
    void this.loadTargets();
    void this.dashboard.load();
    void this.loadAnalytics();
  }

  protected current(goal: Goal): number {
    if (goal.id === 'steps') return this.todaySteps().steps;
    if (goal.id === 'workouts') return this.weeklyWorkouts();
    return this.weeklyMinutes();
  }

  protected percent(goal: Goal): number {
    return Math.min(Math.round((this.current(goal) / Math.max(goal.target, 1)) * 100), 100);
  }

  protected remainingToday(): number {
    return Math.max(this.goals()[0].target - this.todaySteps().steps, 0);
  }

  protected barHeight(steps: number): number {
    const target = Math.max(this.goals()[0].target, 1);
    return Math.max(Math.min((steps / target) * 100, 100), steps > 0 ? 5 : 0);
  }

  protected async loadTargets(): Promise<void> {
    this.targetsLoading.set(true);
    this.saveError.set('');
    try {
      this.applyTargets(await firstValueFrom(this.goalsApi.getGoals()));
    } catch {
      this.saveError.set('Could not load your targets.');
    } finally {
      this.targetsLoading.set(false);
    }
  }

  protected useLegacyTargets(): void {
    if (this.legacyTargets) this.draft.set(this.legacyTargets.map((goal) => ({ ...goal })));
    this.saved.set(false);
  }

  protected async save(): Promise<void> {
    if (this.saving()) return;
    const [steps, workouts, minutes] = this.draft();
    if (![steps.target, workouts.target, minutes.target].every(isTarget)) {
      this.saveError.set('Enter a positive whole number for each target.');
      return;
    }
    this.saving.set(true);
    this.saved.set(false);
    this.saveError.set('');
    try {
      const updated = await firstValueFrom(this.goalsApi.saveGoals({
        daily_step_target: steps.target,
        weekly_workout_target: workouts.target,
        weekly_minute_target: minutes.target,
      }));
      this.applyTargets(updated);
      this.saved.set(true);
      void this.dashboard.load();
    } catch {
      this.saveError.set('Could not save your targets. Try again.');
    } finally {
      this.saving.set(false);
    }
  }

  private applyTargets(targets: GoalTargets): void {
    const updated = DEFAULT_GOALS.map((goal) => ({ ...goal, target: targets[goal.key] }));
    this.goals.set(updated);
    this.draft.set(updated.map((goal) => ({ ...goal })));
  }

  private async loadAnalytics(): Promise<void> {
    try { this.analytics.set(await firstValueFrom(this.analyticsApi.workouts('week'))); }
    catch { this.analyticsFailed.set(true); }
    finally { this.busy.set(false); }
  }

  private readLegacyTargets(): Goal[] | null {
    try {
      const stored: unknown = JSON.parse(localStorage.getItem('pulse.goals') ?? 'null');
      if (!Array.isArray(stored)) return null;
      let hasValidTarget = false;
      const targets = DEFAULT_GOALS.map((fallback) => {
        const item = stored.find((candidate) => candidate?.id === fallback.id);
        if (!isTarget(item?.target)) return { ...fallback };
        hasValidTarget = true;
        return { ...fallback, target: item.target };
      });
      return hasValidTarget ? targets : null;
    } catch {
      return null;
    }
  }
}

function isTarget(value: unknown): value is number {
  return typeof value === 'number' && Number.isInteger(value) && value > 0 && value <= 2_147_483_647;
}
