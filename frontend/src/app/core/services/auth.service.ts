import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { API_BASE_URL } from '../config/api.config';

export interface User {
  id: number;
  fullName: string;
  email: string;
  birthDate: string;
}

export interface TrainerAccount {
  id: number;
  fullName: string;
  email: string;
  trainingFocus: string | null;
  qualificationReference: string;
}

export interface RegisterData {
  fullName: string;
  email: string;
  birthDate: string;
  password: string;
}

export interface AccountUpdateData {
  fullName: string;
  email: string;
  currentPassword?: string;
  newPassword?: string;
}

export type AuthResult = { ok: true; role: 'member' | 'trainer' | 'admin' } | { ok: false; error: string };

/** Shapes returned by the FastAPI backend (backend/app/schemas/auth.py). */
interface ApiUser { user_id: number; full_name: string; email: string; birth_date: string }
interface TokenResponse { access_token: string; token_type: string; role?: 'member' | 'patient' | 'admin'; user: ApiUser }
interface ApiTrainer { trainer_id: number; full_name: string; email: string; training_focus: string | null; qualification_reference: string }
interface TrainerTokenResponse { access_token: string; token_type: string; trainer: ApiTrainer }

type Session =
  | { token: string; role: 'member' | 'admin'; user: User }
  | { token: string; role: 'trainer'; trainer: TrainerAccount };

const SESSION_KEY = 'pulse.session';
const TRAINER_SESSION_KEY = 'pulse.trainer.session';
const ACTIVE_ROLE_KEY = 'pulse.active-role';

/**
 * Authentication against the FastAPI backend (POST /auth/register, POST /auth/login).
 * The public API (register, login, logout, user, isLoggedIn, initials) is the same as in the
 * first mock version, so the login and register pages did not need to change.
 *
 * The JWT is kept in localStorage so the session survives a page refresh.
 */
@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly base = inject(API_BASE_URL);

  private readonly _session = signal<Session | null>(this.loadSession());

  readonly role = computed(() => this._session()?.role ?? null);
  readonly user = computed(() => {
    const session = this._session();
    return session && session.role !== 'trainer' ? session.user : null;
  });
  readonly trainer = computed(() => {
    const session = this._session();
    return session?.role === 'trainer' ? session.trainer : null;
  });
  readonly accountName = computed(() => this.user()?.fullName ?? this.trainer()?.fullName ?? '');
  readonly token = computed(() => this._session()?.token ?? null);
  readonly isLoggedIn = computed(() => this._session() !== null);
  readonly initials = computed(() => {
    const name = this.accountName().trim();
    return name.split(/\s+/).slice(0, 2).map((p) => p[0]?.toUpperCase() ?? '').join('') || '?';
  });

  async register(data: RegisterData): Promise<AuthResult> {
    return this.authenticate('/auth/register', {
      full_name: data.fullName.trim(),
      email: data.email.trim().toLowerCase(),
      birth_date: data.birthDate,
      password: data.password,
    }, 'Registration failed. Please try again.');
  }

  async login(email: string, password: string): Promise<AuthResult> {
    return this.authenticate('/auth/login', {
      email: email.trim().toLowerCase(),
      password,
    }, 'Login failed. Please try again.');
  }

  async loginTrainer(email: string, password: string): Promise<AuthResult> {
    try {
      const result = await firstValueFrom(this.http.post<TrainerTokenResponse>(`${this.base}/auth/trainer/login`, {
        email: email.trim().toLowerCase(),
        password,
      }));
      this.activateSession({
        token: result.access_token,
        role: 'trainer',
        trainer: {
          id: result.trainer.trainer_id,
          fullName: result.trainer.full_name,
          email: result.trainer.email,
          trainingFocus: result.trainer.training_focus,
          qualificationReference: result.trainer.qualification_reference,
        },
      });
      return { ok: true, role: 'trainer' };
    } catch (e) {
      return { ok: false, error: this.messageFrom(e, 'Trainer login failed. Please try again.') };
    }
  }

  logout(): void {
    this._session.set(null);
    try {
      localStorage.removeItem(SESSION_KEY);
      localStorage.removeItem(TRAINER_SESSION_KEY);
      localStorage.removeItem('pulse.doctor.session');
      localStorage.removeItem(ACTIVE_ROLE_KEY);
    } catch { /* storage unavailable */ }
  }

  async updateAccount(data: AccountUpdateData): Promise<AuthResult> {
    if (this.role() !== 'member' && this.role() !== 'admin') return { ok: false, error: 'Only member accounts can update these details.' };
    const body: Record<string, string> = {
      full_name: data.fullName.trim(),
      email: data.email.trim().toLowerCase(),
    };
    if (data.newPassword) {
      body['current_password'] = data.currentPassword ?? '';
      body['new_password'] = data.newPassword;
    }
    try {
      const user = await firstValueFrom(this.http.patch<ApiUser>(`${this.base}/auth/me`, body));
      this._session.update((session) => session && session.role !== 'trainer' ? {
        ...session,
        user: { id: user.user_id, fullName: user.full_name, email: user.email, birthDate: user.birth_date },
      } : session);
      const session = this._session();
      if (session && session.role !== 'trainer') this.activateSession(session);
      return { ok: true, role: session?.role === 'admin' ? 'admin' : 'member' };
    } catch (e) {
      return { ok: false, error: this.messageFrom(e, 'Could not update your account.') };
    }
  }

  private async authenticate(path: string, body: object, fallbackError: string): Promise<AuthResult> {
    try {
      const res = await firstValueFrom(this.http.post<TokenResponse>(`${this.base}${path}`, body));
      const session: Session = {
        token: res.access_token,
        role: res.role === 'admin' ? 'admin' : 'member',
        user: {
          id: res.user.user_id,
          fullName: res.user.full_name,
          email: res.user.email,
          birthDate: res.user.birth_date,
        },
      };
      this.activateSession(session);
      return { ok: true, role: res.role === 'admin' ? 'admin' : 'member' };
    } catch (e) {
      return { ok: false, error: this.messageFrom(e, fallbackError) };
    }
  }

  private messageFrom(e: unknown, fallback: string): string {
    if (e instanceof HttpErrorResponse) {
      if (e.status === 0) return 'Cannot reach the server. Make sure the backend is running.';
      const detail = e.error?.detail;
      if (typeof detail === 'string') return detail;
      if (Array.isArray(detail) && detail[0]?.msg) {
        return String(detail[0].msg).replace(/^Value error,\s*/, '');
      }
    }
    return fallback;
  }

  /** Restores the session after a page refresh; drops it if the token has expired. */
  private loadSession(): Session | null {
    try {
      const activeRole = localStorage.getItem(ACTIVE_ROLE_KEY);
      const storageKey = activeRole === 'trainer' ? TRAINER_SESSION_KEY : SESSION_KEY;
      const raw = localStorage.getItem(storageKey);
      if (!raw) return null;
      const s = JSON.parse(raw) as Partial<Session> & { user?: User; trainer?: TrainerAccount };
      if (typeof s.token !== 'string' || this.isExpired(s.token)) {
        localStorage.removeItem(storageKey);
        localStorage.removeItem(ACTIVE_ROLE_KEY);
        return null;
      }
      if (activeRole === 'trainer' && s.trainer && typeof s.trainer.id === 'number') {
        return { token: s.token, role: 'trainer', trainer: s.trainer };
      }
      if (activeRole !== 'trainer' && activeRole !== 'doctor' && s.user && typeof s.user.id === 'number') {
        return { token: s.token, role: activeRole === 'admin' || s.role === 'admin' ? 'admin' : 'member', user: s.user };
      }
      if (activeRole === 'doctor') localStorage.removeItem('pulse.doctor.session');
      localStorage.removeItem(storageKey);
      localStorage.removeItem(ACTIVE_ROLE_KEY);
      return null;
    } catch {
      return null;
    }
  }

  private isExpired(token: string): boolean {
    try {
      const payload = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')));
      return typeof payload.exp === 'number' && payload.exp * 1000 <= Date.now();
    } catch {
      return true;
    }
  }

  private activateSession(session: Session): void {
    this._session.set(session);
    try {
      const trainer = session.role === 'trainer';
      localStorage.setItem(ACTIVE_ROLE_KEY, session.role);
      localStorage.setItem(trainer ? TRAINER_SESSION_KEY : SESSION_KEY, JSON.stringify(session));
      localStorage.removeItem(trainer ? SESSION_KEY : TRAINER_SESSION_KEY);
      localStorage.removeItem('pulse.doctor.session');
    } catch { /* storage unavailable */ }
  }
}
