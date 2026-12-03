import { DatePipe } from '@angular/common';
import { TitleCasePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { describeHttpError } from '../../core/http/error-message';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { ConnectionsApiService, TrainerMemberPlan, TrainerMemberTask, TrainerTaskCategory } from '../../core/services/api/connections-api.service';
import { TrainerCoachingStateService } from '../../core/services/trainer-coaching-state.service';

@Component({
  selector: 'app-trainer-tasks-card',
  imports: [DatePipe, TitleCasePipe, TranslatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-tasks-card.html',
  styleUrl: './trainer-tasks-card.scss',
})
export class TrainerTasksCard {
  private readonly api = inject(ConnectionsApiService);
  private readonly coaching = inject(TrainerCoachingStateService);
  protected readonly plans = this.coaching.plans;
  protected readonly tasks = signal<TrainerMemberTask[]>([]);
  protected readonly loading = signal(true);
  protected readonly busy = signal<number | null>(null);
  protected readonly error = signal('');
  protected readonly activeTasks = computed(() => this.tasks().filter((task) => task.status === 'active'));
  protected readonly completedCount = computed(() => this.tasks().filter((task) => task.status === 'completed').length);
  protected readonly todayWorkouts = computed(() => this.plans().filter((plan) => plan.status === 'active' && this.isTodayScheduled(plan)));
  protected readonly todayCount = computed(() => this.tasks().filter((task) => task.status === 'active' && task.due_date === this.todayIso()).length + this.todayWorkouts().filter((plan) => !this.hasCompletedToday(plan)).length);

  constructor() { void this.load(); }

  protected async load(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    try {
      const [tasks, plans] = await Promise.all([this.api.getMyTrainerTasks(), this.api.getMyTrainerPlans()]);
      this.tasks.set(tasks);
      this.coaching.setPlans(plans);
    }
    catch (e) { this.error.set(describeHttpError(e, 'Could not load tasks from your trainer.')); }
    finally { this.loading.set(false); }
  }

  protected async complete(task: TrainerMemberTask): Promise<void> {
    this.busy.set(task.task_id);
    this.error.set('');
    try {
      const completed = await this.api.completeMyTrainerTask(task.task_id);
      this.tasks.update((items) => items.map((item) => item.task_id === completed.task_id ? completed : item));
    } catch (e) { this.error.set(describeHttpError(e, 'Could not mark this task complete.')); }
    finally { this.busy.set(null); }
  }

  protected taskIcon(category: TrainerTaskCategory): string {
    return ({ workout: '🏋️', nutrition: '🥗', recovery: '🧘', measurement: '📏', general: '✨' })[category];
  }

  protected isOverdue(task: TrainerMemberTask): boolean {
    return task.status === 'active' && !!task.due_date && task.due_date < this.todayIso();
  }

  protected isDueToday(task: TrainerMemberTask): boolean { return task.due_date === this.todayIso(); }
  protected isTodayScheduled(plan: TrainerMemberPlan): boolean {
    const weekday = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'][new Date().getDay()];
    return plan.schedule_days.includes(weekday as TrainerMemberPlan['schedule_days'][number]);
  }
  protected hasCompletedToday(plan: TrainerMemberPlan): boolean { return plan.completed_sessions.includes(this.todayIso()); }

  protected async completeWorkout(plan: TrainerMemberPlan): Promise<void> {
    this.busy.set(-plan.plan_id);
    this.error.set('');
    try {
      const completion = await this.api.completeMyTrainerPlanSession(plan.plan_id);
      this.coaching.addCompletedSession(plan.plan_id, completion.completed_on);
    } catch (e) { this.error.set(describeHttpError(e, 'Could not log this workout.')); }
    finally { this.busy.set(null); }
  }
  private todayIso(): string {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
  }
}
