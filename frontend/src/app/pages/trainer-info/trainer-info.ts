import { ChangeDetectionStrategy, Component } from '@angular/core';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { TrainerConnectionsCard } from '../dashboard/trainer-connections-card';
import { TrainerFeedbackCard } from '../dashboard/trainer-feedback-card';
import { TrainerPlansCard } from '../dashboard/trainer-plans-card';
import { TrainerTasksCard } from '../dashboard/trainer-tasks-card';

@Component({
  selector: 'app-trainer-info',
  imports: [TranslatePipe, TrainerConnectionsCard, TrainerFeedbackCard, TrainerPlansCard, TrainerTasksCard],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './trainer-info.html',
  styleUrl: './trainer-info.scss',
})
export class TrainerInfoPage {}
