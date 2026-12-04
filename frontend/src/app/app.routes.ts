import { Routes } from '@angular/router';
import { Shell } from './layout/shell/shell';
import { adminGuard, guestGuard, memberGuard, trainerGuard } from './core/guards/auth.guard';

export const routes: Routes = [
  {
    path: 'login',
    title: 'Log in',
    canActivate: [guestGuard],
    loadComponent: () => import('./pages/auth/login/login').then((m) => m.Login),
  },
  {
    path: 'register',
    title: 'Create account',
    canActivate: [guestGuard],
    loadComponent: () => import('./pages/auth/register/register').then((m) => m.Register),
  },
  {
    path: 'trainer-apply',
    title: 'Apply as a trainer',
    loadComponent: () => import('./pages/trainer-application/trainer-application').then((m) => m.TrainerApplicationPage),
  },
  {
    path: 'admin',
    title: 'Trainer applications',
    canActivate: [adminGuard],
    loadComponent: () => import('./pages/admin/admin').then((m) => m.Admin),
  },
  { path: 'doctor-apply', pathMatch: 'full', redirectTo: 'trainer-apply' },
  { path: 'doctor', pathMatch: 'full', redirectTo: 'trainer' },
  {
    path: 'trainer',
    title: 'Trainer portal',
    canActivate: [trainerGuard],
    loadComponent: () => import('./pages/trainer-layout/trainer-layout').then((m) => m.TrainerLayout),
    children: [
      {
        path: '',
        pathMatch: 'full',
        title: 'Trainer overview',
        loadComponent: () => import('./pages/trainer-home/trainer-home').then((m) => m.TrainerHome),
      },
      {
        path: 'members',
        title: 'Members',
        loadComponent: () => import('./pages/trainer-members/trainer-members').then((m) => m.TrainerMembers),
      },
      {
        path: 'profile',
        title: 'Trainer profile',
        loadComponent: () => import('./pages/trainer-profile/trainer-profile').then((m) => m.TrainerProfile),
      },
      {
        path: 'settings',
        title: 'Settings',
        loadComponent: () => import('./pages/trainer-settings/trainer-settings').then((m) => m.TrainerSettings),
      },
    ],
  },
  {
    path: '',
    component: Shell,
    canActivate: [memberGuard],
    children: [
      {
        path: 'notifications',
        title: 'Notifications',
        loadComponent: () => import('./pages/notifications/notifications').then(m => m.Notifications),
      },
      { path: 'access-history', title: 'Trainer Access History', loadComponent: () => import('./pages/access-history/access-history').then(m => m.AccessHistory) },
      { path: '', pathMatch: 'full', redirectTo: 'dashboard' },
      {
        path: 'dashboard',
        title: 'Dashboard',
        loadComponent: () => import('./pages/dashboard/dashboard').then((m) => m.Dashboard),
      },
      {
        path: 'activity',
        title: 'Activity',
        loadComponent: () => import('./pages/activity/activity').then((m) => m.Activity),
      },
      {
        path: 'history',
        title: 'History',
        loadComponent: () => import('./pages/history/history').then((m) => m.History),
      },
      {
        path: 'history/:id',
        title: 'Workout details',
        loadComponent: () => import('./pages/workout-details/workout-details').then((m) => m.WorkoutDetails),
      },
      {
        path: 'goals',
        title: 'Goals',
        loadComponent: () => import('./pages/goals/goals').then((m) => m.Goals),
      },
      {
        path: 'trainer-info',
        title: 'My trainer',
        loadComponent: () => import('./pages/trainer-info/trainer-info').then((m) => m.TrainerInfoPage),
      },
      { path: 'tasks', pathMatch: 'full', redirectTo: 'trainer-info' },
      {
        path: 'settings',
        title: 'Settings',
        loadComponent: () => import('./pages/settings/settings').then((m) => m.Settings),
      },
      {
        path: 'profile',
        title: 'Profile',
        loadComponent: () => import('./pages/profile/profile').then((m) => m.Profile),
      },
      { path: '**', redirectTo: 'dashboard' },
    ],
  },
];
