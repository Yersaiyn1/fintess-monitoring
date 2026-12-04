import { DatePipe } from '@angular/common';
import { HttpClient, HttpParams } from '@angular/common/http';
import { ChangeDetectionStrategy, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { firstValueFrom } from 'rxjs';
import { API_BASE_URL } from '../../core/config/api.config';
import { TranslatePipe } from '../../core/i18n/translate.pipe';

interface HistoryEntry {
  log_id: number;
  trainer_name: string;
  accessed_at: string;
  action: string;
  result: string;
}
interface HistoryPage { items: HistoryEntry[]; has_more: boolean; }

@Component({
  selector: 'app-access-history',
  imports: [DatePipe, FormsModule, RouterLink, TranslatePipe],
  templateUrl: './access-history.html',
  styleUrl: './access-history.scss',
  changeDetection: ChangeDetectionStrategy.OnPush,
})
export class AccessHistory {
  private readonly http = inject(HttpClient);
  private readonly url = inject(API_BASE_URL) + '/access-history';
  readonly items = signal<HistoryEntry[]>([]);
  readonly busy = signal(false);
  readonly error = signal('');
  readonly hasMore = signal(false);
  readonly page = signal(0);
  readonly limit = 20;
  trainer = '';
  fromDate = '';
  toDate = '';
  result = '';
  private filters = new HttpParams();

  constructor() { void this.applyFilters(); }

  async applyFilters(): Promise<void> {
    if (this.busy()) return;
    if (this.fromDate && this.toDate && this.fromDate > this.toDate) {
      this.error.set('Invalid date range.');
      return;
    }
    let params = new HttpParams();
    if (this.trainer.trim()) params = params.set('trainer', this.trainer.trim());
    if (this.fromDate) params = params.set('from_date', this.fromDate);
    if (this.toDate) params = params.set('to_date', this.toDate);
    if (this.result) params = params.set('result', this.result);
    this.filters = params;
    await this.load(0);
  }

  reset(): void {
    this.trainer = this.fromDate = this.toDate = this.result = '';
    void this.applyFilters();
  }

  async load(page: number): Promise<void> {
    if (this.busy() || page < 0) return;
    this.busy.set(true);
    this.error.set('');
    try {
      const params = this.filters.set('limit', this.limit).set('offset', page * this.limit);
      const response = await firstValueFrom(this.http.get<HistoryPage>(this.url, { params }));
      this.items.set(response.items);
      this.hasMore.set(response.has_more);
      this.page.set(page);
    } catch {
      this.items.set([]);
      this.hasMore.set(false);
      this.error.set('Could not load access history.');
    } finally { this.busy.set(false); }
  }
}
