import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { API_BASE_URL } from '../../config/api.config';

export interface Reminder {
  trainer_id: number;
  trainer_name: string;
  access_end: string;
  days_left: number;
  priority: 'HIGH' | 'NORMAL';
  is_read: boolean;
}

export interface InboxNotification {
  notification_id: string;
  kind: 'trainer_access' | 'trainer_feedback' | 'achievement';
  title: string;
  message: string;
  created_at: string;
  is_read: boolean;
  priority: 'HIGH' | 'NORMAL' | null;
  days_remaining: number | null;
}

@Injectable({ providedIn: 'root' })
export class NotificationsApi {
  private readonly http = inject(HttpClient);
  private readonly url = inject(API_BASE_URL) + '/notifications';

  list() { return this.http.get<Reminder[]>(this.url); }
  inbox() { return this.http.get<InboxNotification[]>(this.url + '/inbox'); }
  markInboxAll() { return this.http.post<void>(this.url + '/inbox/read-all', {}); }
  markInboxOne(item: InboxNotification) {
    return this.http.post<void>(this.url + '/inbox/' + encodeURIComponent(item.notification_id) + '/read', {});
  }
  markAll() { return this.http.post<void>(this.url + '/read-all', {}); }
  markOne(item: Reminder) {
    return this.http.post<void>(this.url + '/' + item.trainer_id + '/' + item.access_end + '/read', {});
  }
}
