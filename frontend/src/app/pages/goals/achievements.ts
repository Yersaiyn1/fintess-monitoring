import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { TranslatePipe } from '../../core/i18n/translate.pipe';
import { DashboardDataService } from '../../core/services/dashboard-data.service';
import { Icon } from '../../shared/icon/icon';

@Component({
  selector: 'app-achievements',
  imports: [DecimalPipe, Icon, TranslatePipe],
  templateUrl: './achievements.html',
  styleUrl: './achievements.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class Achievements {
  private readonly dashboard = inject(DashboardDataService);
  protected readonly dashboardLoading = this.dashboard.loading;
  protected readonly dashboardError = this.dashboard.error;
  protected readonly achievements = computed(() => {
    const week = this.dashboard.week();
    return [
      {
        title: '10,000-step day', unit: 'steps', icon: 'footsteps' as const, target: 10_000,
        value: Math.max(0, ...week.map((day) => day.steps)),
      },
      {
        title: '500 kcal in a day', unit: 'kcal', icon: 'flame' as const, target: 500,
        value: Math.max(0, ...week.map((day) => day.calories)),
      },
      {
        title: '150 active minutes', unit: 'minutes', icon: 'clock' as const, target: 150,
        value: week.reduce((total, day) => total + day.activeMinutes, 0),
      },
    ];
  });
}
