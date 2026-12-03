import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { describeHttpError } from '../../core/http/error-message';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { ConnectionsApiService, TrainerMemberComment } from '../../core/services/api/connections-api.service';

@Component({
  selector: 'app-trainer-feedback-card',
  imports: [DatePipe, TranslatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-feedback-card.html',
  styleUrl: './trainer-feedback-card.scss',
})
export class TrainerFeedbackCard {
  private readonly api = inject(ConnectionsApiService);
  protected readonly comments = signal<TrainerMemberComment[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal('');

  constructor() { void this.load(); }

  protected async load(): Promise<void> {
    this.loading.set(true);
    this.error.set('');
    try { this.comments.set(await this.api.getMyTrainerComments()); }
    catch (e) { this.error.set(describeHttpError(e, 'Could not load trainer feedback.')); }
    finally { this.loading.set(false); }
  }
}
