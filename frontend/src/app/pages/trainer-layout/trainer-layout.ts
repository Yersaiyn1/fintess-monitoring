import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { toSignal } from '@angular/core/rxjs-interop';
import { NavigationEnd, Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { filter, map } from 'rxjs';
import { AuthService } from '../../core/services/auth.service';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { Icon } from '../../shared/icon/icon';
import { NavItem } from '../../core/models/stat.model';
import { UserPreferencesService } from '../../core/services/user-preferences.service';

@Component({
  selector: 'app-trainer-layout',
  imports: [RouterLink, RouterLinkActive, RouterOutlet, TranslatePipe, Icon],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-layout.html',
  styleUrl: './trainer-layout.scss',
})
export class TrainerLayout {
  protected readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  protected readonly preferences = inject(UserPreferencesService).preferences;
  protected readonly menuOpen = signal(false);
  protected readonly pageTitle = toSignal(
    this.router.events.pipe(
      filter((event): event is NavigationEnd => event instanceof NavigationEnd),
      map(() => {
        let route = this.router.routerState.snapshot.root;
        while (route.firstChild) route = route.firstChild;
        return (route.title as string | undefined) ?? 'Trainer overview';
      }),
    ),
    { initialValue: 'Trainer overview' },
  );
  protected readonly navItems: NavItem[] = [
    { label: 'Overview', path: '/trainer', icon: 'dashboard' },
    { label: 'Members', path: '/trainer/members', icon: 'members' },
    { label: 'Profile', path: '/trainer/profile', icon: 'profile' },
    { label: 'Settings', path: '/trainer/settings', icon: 'settings' },
  ];

  protected toggleMenu(): void { this.menuOpen.update((open) => !open); }
  protected closeMenu(): void { this.menuOpen.set(false); }

  protected async logout(): Promise<void> {
    this.auth.logout();
    await this.router.navigateByUrl('/login');
  }
}
