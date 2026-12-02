import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { describeHttpError } from '../../core/http/error-message';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { ConnectionsApiService, TrainerMemberPlan } from '../../core/services/api/connections-api.service';

@Component({
  selector: 'app-trainer-plans-card',
  imports: [DatePipe, TranslatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-plans-card.html',
  styleUrl: './trainer-plans-card.scss',
})
export class TrainerPlansCard {
  private readonly api = inject(ConnectionsApiService);
  protected readonly plans = signal<TrainerMemberPlan[]>([]);
  protected readonly loading = signal(true);
  protected readonly busy = signal<number | null>(null);
  protected readonly error = signal('');
  protected readonly activePlans = computed(() => this.plans().filter((plan) => plan.status === 'active'));
  protected readonly completedCount = computed(() => this.plans().filter((plan) => plan.status === 'completed').length);

  constructor() { void this.load(); }

  protected async load(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    try { this.plans.set(await this.api.getMyTrainerPlans()); }
    catch (e) { this.error.set(describeHttpError(e, 'Could not load your training plans.')); }
    finally { this.loading.set(false); }
  }

  protected async complete(plan: TrainerMemberPlan): Promise<void> {
    this.busy.set(plan.plan_id);
    this.error.set('');
    try {
      const completed = await this.api.completeMyTrainerPlan(plan.plan_id);
      this.plans.update((items) => items.map((item) => item.plan_id === completed.plan_id ? completed : item));
    } catch (e) { this.error.set(describeHttpError(e, 'Could not mark this plan complete.')); }
    finally { this.busy.set(null); }
  }
}
