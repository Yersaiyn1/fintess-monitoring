import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/services/auth.service';
import { ConnectionsApiService, TrainerMemberConnections } from '../../core/services/api/connections-api.service';
import { describeHttpError } from '../../core/http/error-message';
import { TranslatePipe } from '../../core/i18n/translate.pipe';

@Component({
  selector: 'app-trainer-home',
  imports: [RouterLink, TranslatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-home.html',
  styleUrl: './trainer-home.scss',
})
export class TrainerHome {
  protected readonly auth = inject(AuthService);
  private readonly connectionsApi = inject(ConnectionsApiService);
  protected readonly connections = signal<TrainerMemberConnections | null>(null);
  protected readonly loadingConnections = signal(true);
  protected readonly connectionBusy = signal('');
  protected readonly connectionError = signal('');
  protected readonly connectionNotice = signal('');

  constructor() { void this.loadConnections(); }

  protected async loadConnections(): Promise<void> {
    this.loadingConnections.set(true);
    this.connectionError.set('');
    try { this.connections.set(await this.connectionsApi.getTrainerConnections()); }
    catch (e) { this.connectionError.set(describeHttpError(e, 'Could not load member connections.')); }
    finally { this.loadingConnections.set(false); }
  }

  protected async reviewRequest(requestId: number, decision: 'accept' | 'decline'): Promise<void> {
    this.connectionBusy.set(`request:${requestId}`);
    this.connectionError.set('');
    this.connectionNotice.set('');
    try {
      await this.connectionsApi.reviewRequest(requestId, decision);
      this.connectionNotice.set(decision === 'accept' ? 'Member connected for 90 days.' : 'Connection request declined.');
      await this.loadConnections();
    } catch (e) { this.connectionError.set(describeHttpError(e, 'Could not update the connection request.')); }
    finally { this.connectionBusy.set(''); }
  }

}
