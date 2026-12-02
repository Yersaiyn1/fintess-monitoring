import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { describeHttpError } from '../../core/http/error-message';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { ConnectionsApiService, MemberConnectionOverview } from '../../core/services/api/connections-api.service';

@Component({
  selector: 'app-trainer-connections-card',
  imports: [DatePipe, TranslatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-connections-card.html',
  styleUrl: './trainer-connections-card.scss',
})
export class TrainerConnectionsCard {
  private readonly api = inject(ConnectionsApiService);
  protected readonly data = signal<MemberConnectionOverview | null>(null);
  protected readonly loading = signal(true);
  protected readonly busy = signal('');
  protected readonly error = signal('');
  protected readonly notice = signal('');
  protected readonly pendingRequest = computed(() => this.data()?.pending_requests[0] ?? null);
  protected readonly availableTrainers = computed(() => {
    const data = this.data();
    if (!data) return [];
    const connectedIds = new Set(data.active_trainers.map((connection) => connection.trainer.trainer_id));
    return data.available_trainers.filter((trainer) => !connectedIds.has(trainer.trainer_id));
  });

  constructor() { void this.reload(); }

  protected async reload(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    try { this.data.set(await this.api.getMemberConnections()); }
    catch (e) { this.error.set(describeHttpError(e, 'Could not load trainer connections.')); }
    finally { this.loading.set(false); }
  }

  protected async request(trainerId: number): Promise<void> {
    this.busy.set(`request:${trainerId}`);
    this.error.set('');
    this.notice.set('');
    try {
      await this.api.requestTrainer(trainerId);
      this.notice.set('Connection request sent.');
      await this.reload();
    } catch (e) { this.error.set(describeHttpError(e, 'Could not send the connection request.')); }
    finally { this.busy.set(''); }
  }

  protected async cancel(requestId: number): Promise<void> {
    this.busy.set(`cancel:${requestId}`);
    this.error.set('');
    this.notice.set('');
    try {
      await this.api.cancelRequest(requestId);
      this.notice.set('Connection request cancelled.');
      await this.reload();
    } catch (e) { this.error.set(describeHttpError(e, 'Could not cancel the request.')); }
    finally { this.busy.set(''); }
  }

  protected async disconnect(trainerId: number): Promise<void> {
    this.busy.set(`disconnect:${trainerId}`);
    this.error.set('');
    this.notice.set('');
    try {
      await this.api.disconnectFromTrainer(trainerId);
      this.notice.set('Trainer disconnected.');
      await this.reload();
    } catch (e) { this.error.set(describeHttpError(e, 'Could not disconnect from this trainer.')); }
    finally { this.busy.set(''); }
  }
}
