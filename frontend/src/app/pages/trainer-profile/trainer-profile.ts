import { ChangeDetectionStrategy, Component, inject } from '@angular/core';
import { AuthService } from '../../core/services/auth.service';
import { TranslatePipe } from '../../core/i18n/translate.pipe';

@Component({
  selector: 'app-trainer-profile',
  imports: [TranslatePipe],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-profile.html',
  styleUrl: './trainer-profile.scss',
})
export class TrainerProfile {
  protected readonly auth = inject(AuthService);
}
