import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../services/auth.service';

/** Only member accounts can open the member application. */
export const memberGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (auth.role() === 'member') return true;
  return router.createUrlTree([auth.role() === 'trainer' ? '/trainer' : auth.role() === 'admin' ? '/admin' : '/login']);
};

/** Only trainer accounts can open the trainer area. */
export const trainerGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (auth.role() === 'trainer') return true;
  return router.createUrlTree([auth.role() === 'admin' ? '/admin' : auth.role() === 'member' ? '/dashboard' : '/login']);
};

/** Only users explicitly marked as administrators can open the review portal. */
export const adminGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (auth.role() === 'admin') return true;
  return router.createUrlTree([auth.role() === 'trainer' ? '/trainer' : auth.role() === 'member' ? '/dashboard' : '/login']);
};

/** Logged-in users do not need the login/register pages. */
export const guestGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  return auth.isLoggedIn()
    ? inject(Router).createUrlTree([auth.role() === 'trainer' ? '/trainer' : auth.role() === 'admin' ? '/admin' : '/dashboard'])
    : true;
};
