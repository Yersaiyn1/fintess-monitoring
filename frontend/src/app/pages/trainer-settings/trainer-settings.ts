import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { SidebarMode, UserPreferencesService } from '../../core/services/user-preferences.service';

@Component({
  selector: 'app-trainer-settings',
  imports: [FormsModule, TranslatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-settings.html',
  styleUrl: '../settings/settings.scss',
})
export class TrainerSettings {
  private readonly preferencesService = inject(UserPreferencesService);
  protected readonly preferences = this.preferencesService.preferences;
  protected readonly saved = signal(false);

  protected update(changes: Parameters<UserPreferencesService['update']>[0]): void {
    this.preferencesService.update(changes);
    this.saved.set(true);
  }

  protected setSidebarMode(mode: SidebarMode): void { this.update({ sidebarMode: mode }); }
}
