import { ChangeDetectionStrategy, Component, computed, HostListener, inject, input, output, signal } from '@angular/core';
import { DatePipe } from '@angular/common';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink } from '@angular/router';
import { firstValueFrom, interval, filter } from 'rxjs';
import { AuthService } from '../../core/services/auth.service';
import { Icon } from '../../shared/icon/icon';
import { UserPreferencesService } from '../../core/services/user-preferences.service';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { InboxNotification, NotificationsApi } from '../../core/services/api/notifications-api.service';

@Component({
  selector: 'app-navbar',
  imports: [Icon, RouterLink, TranslatePipe, DatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './navbar.html',
  styleUrl: './navbar.scss',
})
export class Navbar {
  readonly title = input('Dashboard');
  readonly menuToggle = output<void>();

  protected readonly auth = inject(AuthService);
  private readonly preferences = inject(UserPreferencesService).preferences;
  private readonly router = inject(Router);
  private readonly notifications = inject(NotificationsApi);
  protected readonly unreadCount = signal(0);
  protected readonly notificationsOpen = signal(false);
  protected readonly notificationItems = signal<InboxNotification[]>([]);
  protected readonly notificationPreview = computed(() => this.notificationItems().slice(0, 5));

  constructor() {
    void this.refreshUnread();
    this.router.events.pipe(filter((event) => event instanceof NavigationEnd), takeUntilDestroyed())
      .subscribe(() => void this.refreshUnread());
    interval(30_000).pipe(takeUntilDestroyed()).subscribe(() => void this.refreshUnread());
  }

  private async refreshUnread(): Promise<void> {
    try {
      const items = await firstValueFrom(this.notifications.inbox());
      this.notificationItems.set(items);
      this.unreadCount.set(items.filter((item) => !item.is_read).length);
    } catch { /* Keep the badge quiet if notifications are temporarily unavailable. */ }
  }

  protected async toggleNotifications(): Promise<void> {
    const next = !this.notificationsOpen();
    this.notificationsOpen.set(next);
    if (next) await this.refreshUnread();
  }

  protected closeNotifications(): void { this.notificationsOpen.set(false); }

  @HostListener('document:click', ['$event'])
  protected closeNotificationsOnOutsideClick(event: MouseEvent): void {
    const target = event.target;
    if (this.notificationsOpen() && target instanceof Element && !target.closest('.notification-menu')) {
      this.closeNotifications();
    }
  }

  @HostListener('document:keydown.escape')
  protected closeNotificationsOnEscape(): void { this.closeNotifications(); }

  protected async openNotification(item: InboxNotification): Promise<void> {
    if (!item.is_read) {
      try {
        await firstValueFrom(this.notifications.markInboxOne(item));
        this.notificationItems.update((items) => items.map((entry) => entry.notification_id === item.notification_id ? { ...entry, is_read: true } : entry));
        this.unreadCount.update((count) => Math.max(0, count - 1));
      } catch { /* The full inbox remains available if marking the item fails. */ }
    }
    this.closeNotifications();
    if (item.kind === 'achievement') {
      await this.router.navigateByUrl('/goals');
      return;
    }
    await this.router.navigateByUrl(item.kind === 'trainer_feedback' ? '/dashboard' : '/notifications');
  }

  protected async logout(): Promise<void> {
    this.auth.logout();
    await this.router.navigateByUrl('/login');
  }

  protected readonly today = computed(() => {
    const locale = { kk: 'kk-KZ', en: 'en-US', ru: 'ru-RU' }[this.preferences().language];
    return new Intl.DateTimeFormat(locale, { weekday: 'long', day: 'numeric', month: 'long' }).format(new Date());
  });
}
