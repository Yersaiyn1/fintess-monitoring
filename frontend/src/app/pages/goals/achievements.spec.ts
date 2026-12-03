import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { DailyActivity } from '../../core/models/activity.model';
import { DashboardDataService } from '../../core/services/dashboard-data.service';
import { UserPreferencesService } from '../../core/services/user-preferences.service';
import { Achievements } from './achievements';

describe('Achievements', () => {
  it('counts single-day thresholds separately from the seven-day activity total', async () => {
    const week = signal<DailyActivity[]>([
      { date: '2026-12-02', label: 'Wed', steps: 6000, calories: 550, activeMinutes: 70, distanceKm: 4.5 },
      { date: '2026-12-03', label: 'Thu', steps: 5000, calories: 300, activeMinutes: 80, distanceKm: 3.75 },
    ]);
    await TestBed.configureTestingModule({
      imports: [Achievements],
      providers: [{
        provide: DashboardDataService,
        useValue: { week, loading: signal(false), error: signal('') },
      }],
    }).compileComponents();
    TestBed.inject(UserPreferencesService).update({ language: 'en' });
    const fixture = TestBed.createComponent(Achievements);
    fixture.detectChanges();
    const element: HTMLElement = fixture.nativeElement;
    const cards = element.querySelectorAll<HTMLElement>('.achievement');
    expect(cards[0].textContent).toContain('In progress');
    expect(cards[1].textContent).toContain('Earned');
    expect(cards[2].textContent).toContain('Earned');

    week.update((days) => [{ ...days[0], steps: 10_000 }, days[1]]);
    fixture.detectChanges();
    expect(cards[0].textContent).toContain('Earned');
  });
});
