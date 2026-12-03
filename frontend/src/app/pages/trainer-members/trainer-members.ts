import { DatePipe, DecimalPipe, TitleCasePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { describeHttpError } from '../../core/http/error-message';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { UserPreferencesService } from '../../core/services/user-preferences.service';
import {
  ActiveMemberConnection,
  ConnectionsApiService,
  TrainerMemberConnections,
  TrainerMemberProgress,
  TrainerMemberComment,
  TrainerMemberPlan,
  TrainerMemberTask,
  PlanWeekday,
  TrainerTaskCategory,
  TrainerPlanExercise,
} from '../../core/services/api/connections-api.service';
import { BarChart, ChartBar } from '../../shared/bar-chart/bar-chart';

interface PlanExerciseDraft extends TrainerPlanExercise {}

@Component({
  selector: 'app-trainer-members',
  imports: [DatePipe, DecimalPipe, TitleCasePipe, RouterLink, TranslatePipe, BarChart],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-members.html',
  styleUrl: './trainer-members.scss',
})
export class TrainerMembers {
  private readonly api = inject(ConnectionsApiService);
  private readonly preferences = inject(UserPreferencesService);
  private progressRequest = 0;
  protected readonly connections = signal<TrainerMemberConnections | null>(null);
  protected readonly selectedId = signal<number | null>(null);
  protected readonly progress = signal<TrainerMemberProgress | null>(null);
  protected readonly comments = signal<TrainerMemberComment[]>([]);
  protected readonly plans = signal<TrainerMemberPlan[]>([]);
  protected readonly tasks = signal<TrainerMemberTask[]>([]);
  protected readonly commentDraft = signal('');
  protected readonly planTitle = signal('');
  protected readonly planDescription = signal('');
  protected readonly planTargetDate = signal('');
  protected readonly planFrequency = signal(3);
  protected readonly planScheduleDays = signal<PlanWeekday[]>(['mon', 'wed', 'fri']);
  protected readonly planExercises = signal<PlanExerciseDraft[]>([{ name: '', sets: 3, reps: '8-12', rest_seconds: 60 }]);
  protected readonly taskTitle = signal('');
  protected readonly taskDescription = signal('');
  protected readonly taskDueDate = signal(this.todayIso());
  protected readonly taskPriority = signal<TrainerMemberTask['priority']>('normal');
  protected readonly taskCategory = signal<TrainerTaskCategory>('general');
  protected readonly weekdays: { key: PlanWeekday; label: string }[] = [
    { key: 'mon', label: 'Mon' }, { key: 'tue', label: 'Tue' }, { key: 'wed', label: 'Wed' },
    { key: 'thu', label: 'Thu' }, { key: 'fri', label: 'Fri' }, { key: 'sat', label: 'Sat' }, { key: 'sun', label: 'Sun' },
  ];
  protected readonly memberSearch = signal('');
  protected readonly loadingComments = signal(false);
  protected readonly savingComment = signal(false);
  protected readonly loadingPlans = signal(false);
  protected readonly loadingTasks = signal(false);
  protected readonly savingTask = signal(false);
  protected readonly savingPlan = signal(false);
  protected readonly planBusy = signal<number | null>(null);
  protected readonly taskBusy = signal<number | null>(null);
  protected readonly days = signal<7 | 30>(30);
  protected readonly metric = signal<'steps' | 'calories'>('steps');
  protected readonly loadingMembers = signal(true);
  protected readonly loadingProgress = signal(false);
  protected readonly busy = signal(false);
  protected readonly error = signal('');
  protected readonly notice = signal('');

  protected readonly selectedMember = computed<ActiveMemberConnection | null>(() =>
    this.connections()?.active_members.find((member) => member.user_id === this.selectedId()) ?? null,
  );
  protected readonly canAssignPlan = computed(() => this.planTitle().trim().length > 0);
  protected readonly visibleMembers = computed(() => {
    const query = this.memberSearch().trim().toLocaleLowerCase();
    return (this.connections()?.active_members ?? []).filter((member) =>
      !query || member.full_name.toLocaleLowerCase().includes(query) || member.email.toLocaleLowerCase().includes(query),
    );
  });
  protected readonly commentTemplates = [
    { label: 'Encouragement', text: 'Great consistency this week. Keep it up!' },
    { label: 'Recovery reminder', text: 'Remember to include recovery time and stay hydrated after your workouts.' },
    { label: 'Weekly goal', text: 'For next week, let’s aim for three planned workouts and steady daily movement.' },
  ];
  protected readonly chartBars = computed<ChartBar[]>(() => (this.progress()?.daily ?? []).map((day) => ({
    label: day.date.slice(5),
    value: this.metric() === 'steps' ? day.steps : day.calories_kcal,
  })));
  protected readonly chartUnit = computed(() => this.metric() === 'steps' ? 'steps' : 'kcal');
  protected readonly chartDecimals = computed(() => this.metric() === 'steps' ? 0 : 0);
  protected displayDistance(kilometers: number): number { return this.preferences.distanceFromKm(kilometers); }
  protected distanceUnit(): string { return this.preferences.distanceUnitLabel(); }

  constructor() { void this.loadMembers(); }

  protected async loadMembers(): Promise<void> {
    this.loadingMembers.set(true);
    this.error.set('');
    try {
      const data = await this.api.getTrainerConnections();
      this.connections.set(data);
      if (!data.active_members.some((member) => member.user_id === this.selectedId())) {
        this.selectedId.set(data.active_members[0]?.user_id ?? null);
      }
      const id = this.selectedId();
      if (id !== null) await Promise.all([this.loadProgress(id), this.loadComments(id), this.loadPlans(id), this.loadTasks(id)]);
      else { this.progress.set(null); this.comments.set([]); this.plans.set([]); this.tasks.set([]); }
    } catch (e) {
      this.error.set(describeHttpError(e, 'Could not load connected members.'));
    } finally { this.loadingMembers.set(false); }
  }

  protected async selectMember(member: ActiveMemberConnection): Promise<void> {
    if (this.selectedId() === member.user_id) return;
    this.selectedId.set(member.user_id);
    this.progress.set(null);
    this.comments.set([]);
    this.plans.set([]);
    this.tasks.set([]);
    this.commentDraft.set('');
    this.planTitle.set('');
    this.planDescription.set('');
    this.planTargetDate.set('');
    this.planFrequency.set(3);
    this.planScheduleDays.set(['mon', 'wed', 'fri']);
    this.planExercises.set([{ name: '', sets: 3, reps: '8-12', rest_seconds: 60 }]);
    this.taskTitle.set('');
    this.taskDescription.set('');
    this.taskDueDate.set(this.todayIso());
    this.taskPriority.set('normal');
    this.taskCategory.set('general');
    await Promise.all([this.loadProgress(member.user_id), this.loadComments(member.user_id), this.loadPlans(member.user_id), this.loadTasks(member.user_id)]);
  }

  protected async selectDays(days: 7 | 30): Promise<void> {
    this.days.set(days);
    const id = this.selectedId();
    if (id !== null) await this.loadProgress(id);
  }

  protected async loadProgress(userId: number): Promise<void> {
    const requestId = ++this.progressRequest;
    this.loadingProgress.set(true);
    this.error.set('');
    this.progress.set(null);
    try {
      const report = await this.api.getMemberProgress(userId, this.days());
      if (requestId === this.progressRequest && this.selectedId() === userId) this.progress.set(report);
    } catch (e) {
      if (requestId === this.progressRequest && this.selectedId() === userId) {
        this.progress.set(null);
        this.error.set(describeHttpError(e, 'Could not load this member’s progress.'));
      }
    } finally {
      if (requestId === this.progressRequest) this.loadingProgress.set(false);
    }
  }

  protected async loadComments(userId: number): Promise<void> {
    this.loadingComments.set(true);
    try {
      const comments = await this.api.getTrainerMemberComments(userId);
      if (this.selectedId() === userId) this.comments.set(comments);
    } catch (e) {
      if (this.selectedId() === userId) this.error.set(describeHttpError(e, 'Could not load feedback for this member.'));
    } finally { this.loadingComments.set(false); }
  }

  protected async addComment(): Promise<void> {
    const userId = this.selectedId();
    const text = this.commentDraft().trim();
    if (userId === null || !text || this.savingComment()) return;
    this.savingComment.set(true);
    this.error.set('');
    try {
      const comment = await this.api.addTrainerMemberComment(userId, text);
      if (this.selectedId() === userId) {
        this.comments.update((items) => [comment, ...items]);
        this.commentDraft.set('');
        this.notice.set('Feedback shared with the member.');
      }
    } catch (e) { this.error.set(describeHttpError(e, 'Could not add feedback for this member.')); }
    finally { this.savingComment.set(false); }
  }

  protected useCommentTemplate(text: string): void {
    const current = this.commentDraft().trim();
    this.commentDraft.set(current ? `${current}\n${text}` : text);
  }

  protected async loadPlans(userId: number): Promise<void> {
    this.loadingPlans.set(true);
    try {
      const plans = await this.api.getTrainerMemberPlans(userId);
      if (this.selectedId() === userId) this.plans.set(plans);
    } catch (e) {
      if (this.selectedId() === userId) this.error.set(describeHttpError(e, 'Could not load this member’s training plans.'));
    } finally { this.loadingPlans.set(false); }
  }

  protected async createPlan(): Promise<void> {
    const userId = this.selectedId();
    const title = this.planTitle().trim();
    if (userId === null || !title || this.savingPlan()) return;
    this.savingPlan.set(true);
    this.error.set('');
    try {
      const plan = await this.api.createTrainerMemberPlan(userId, {
        title,
        description: this.planDescription().trim(),
        target_date: this.planTargetDate() || null,
        frequency_per_week: this.planFrequency(),
        schedule_days: this.planScheduleDays(),
        exercises: this.planExercises().filter((exercise) => exercise.name.trim()).map((exercise) => ({ ...exercise, name: exercise.name.trim() })),
      });
      if (this.selectedId() === userId) {
        this.plans.update((items) => [plan, ...items]);
        this.planTitle.set('');
        this.planDescription.set('');
        this.planTargetDate.set('');
        this.planFrequency.set(3);
        this.planScheduleDays.set(['mon', 'wed', 'fri']);
        this.planExercises.set([{ name: '', sets: 3, reps: '8-12', rest_seconds: 60 }]);
        this.notice.set('Training plan assigned to the member.');
      }
    } catch (e) { this.error.set(describeHttpError(e, 'Could not create this training plan.')); }
    finally { this.savingPlan.set(false); }
  }

  protected togglePlanDay(day: PlanWeekday): void {
    const current = this.planScheduleDays();
    const next = current.includes(day) ? current.filter((item) => item !== day) : [...current, day];
    if (!next.length) return;
    this.planScheduleDays.set(this.weekdays.map((option) => option.key).filter((item) => next.includes(item)));
    this.planFrequency.set(next.length);
  }

  protected taskIcon(category: TrainerTaskCategory): string {
    return ({ workout: '🏋️', nutrition: '🥗', recovery: '🧘', measurement: '📏', general: '✨' })[category];
  }

  private todayIso(): string {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`;
  }

  protected async loadTasks(userId: number): Promise<void> {
    this.loadingTasks.set(true);
    try {
      const tasks = await this.api.getTrainerMemberTasks(userId);
      if (this.selectedId() === userId) this.tasks.set(tasks);
    } catch (e) {
      if (this.selectedId() === userId) this.error.set(describeHttpError(e, 'Could not load tasks for this member.'));
    } finally { this.loadingTasks.set(false); }
  }

  protected async createTask(): Promise<void> {
    const userId = this.selectedId();
    const title = this.taskTitle().trim();
    if (userId === null || !title || this.savingTask()) return;
    this.savingTask.set(true);
    this.error.set('');
    try {
      const task = await this.api.createTrainerMemberTask(userId, {
        title, description: this.taskDescription().trim(), due_date: this.taskDueDate() || null,
        priority: this.taskPriority(),
        category: this.taskCategory(),
      });
      if (this.selectedId() === userId) {
        this.tasks.update((items) => [task, ...items]);
        this.taskTitle.set('');
        this.taskDescription.set('');
        this.taskDueDate.set(this.todayIso());
        this.taskPriority.set('normal');
        this.taskCategory.set('general');
        this.notice.set('Task assigned to the member.');
      }
    } catch (e) { this.error.set(describeHttpError(e, 'Could not assign this task.')); }
    finally { this.savingTask.set(false); }
  }

  protected async deleteTask(task: TrainerMemberTask): Promise<void> {
    this.taskBusy.set(task.task_id);
    this.error.set('');
    try {
      await this.api.deleteTrainerMemberTask(task.user_id, task.task_id);
      this.tasks.update((items) => items.filter((item) => item.task_id !== task.task_id));
      this.notice.set('Task deleted.');
    } catch (e) { this.error.set(describeHttpError(e, 'Could not delete this task.')); }
    finally { this.taskBusy.set(null); }
  }

  protected updatePlanExercise(index: number, field: keyof PlanExerciseDraft, value: string): void {
    this.planExercises.update((items) => items.map((exercise, itemIndex) => {
      if (itemIndex !== index) return exercise;
      if (field === 'name' || field === 'reps') return { ...exercise, [field]: value };
      return { ...exercise, [field]: Number(value) };
    }));
  }

  protected addPlanExercise(): void {
    if (this.planExercises().length >= 20) return;
    this.planExercises.update((items) => [...items, { name: '', sets: 3, reps: '8-12', rest_seconds: 60 }]);
  }

  protected removePlanExercise(index: number): void {
    this.planExercises.update((items) => items.length <= 1 ? [{ name: '', sets: 3, reps: '8-12', rest_seconds: 60 }] : items.filter((_, itemIndex) => itemIndex !== index));
  }

  protected async deletePlan(plan: TrainerMemberPlan): Promise<void> {
    this.planBusy.set(plan.plan_id);
    this.error.set('');
    try {
      await this.api.deleteTrainerMemberPlan(plan.user_id, plan.plan_id);
      this.plans.update((items) => items.filter((item) => item.plan_id !== plan.plan_id));
      this.notice.set('Training plan deleted.');
    } catch (e) { this.error.set(describeHttpError(e, 'Could not delete this training plan.')); }
    finally { this.planBusy.set(null); }
  }

  protected async disconnect(member: ActiveMemberConnection): Promise<void> {
    this.busy.set(true);
    this.error.set('');
    this.notice.set('');
    try {
      await this.api.disconnectMember(member.user_id);
      this.notice.set('Member disconnected.');
      await this.loadMembers();
    } catch (e) { this.error.set(describeHttpError(e, 'Could not disconnect this member.')); }
    finally { this.busy.set(false); }
  }
}
