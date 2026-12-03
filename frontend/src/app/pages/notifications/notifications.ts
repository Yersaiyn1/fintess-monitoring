import { DatePipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { InboxNotification, NotificationsApi } from '../../core/services/api/notifications-api.service';
import { RouterLink } from '@angular/router';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { Icon } from '../../shared/icon/icon';

@Component({
  selector: 'app-notifications',
  imports: [TranslatePipe, DatePipe, RouterLink, Icon],
  templateUrl: './notifications.html',
  styleUrl: './notifications.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Notifications {
  private readonly api = inject(NotificationsApi);
  readonly items = signal<InboxNotification[]>([]);
  readonly unreadOnly = signal(false);
  readonly unread = computed(() => this.items().filter(item => !item.is_read).length);
  readonly visibleItems = computed(() => this.unreadOnly() ? this.items().filter(item => !item.is_read) : this.items());
  readonly busy = signal(false);
  readonly error = signal('');

  constructor() { void this.refresh(); }

  async refresh(): Promise<void> {
    this.busy.set(true);
    this.error.set('');
    try { this.items.set(await firstValueFrom(this.api.inbox())); }
    catch { this.error.set('Could not load notifications. Please try again.'); }
    finally { this.busy.set(false); }
  }

  async mark(item?: InboxNotification): Promise<void> {
    this.busy.set(true);
    try {
      await firstValueFrom(item ? this.api.markInboxOne(item) : this.api.markInboxAll());
      await this.refresh();
    } catch {
      this.error.set('Could not update notifications. Reload the list and try again.');
    } finally { this.busy.set(false); }
  }
}
