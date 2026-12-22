import { fetchApi } from '../lib/api';

export interface User {
  id: string;
  email: string;
  name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export const authService = {
  async register(name: string, email: string, password: string): Promise<AuthResponse> {
    const res = await fetchApi<AuthResponse>('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify({ name, email, password }),
    });
    if (res.access_token) {
      localStorage.setItem('access_token', res.access_token);
    }
    return res;
  },

  async login(email: string, password: string): Promise<AuthResponse> {
    const res = await fetchApi<AuthResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    if (res.access_token) {
      localStorage.setItem('access_token', res.access_token);
    }
    return res;
  },

  async logout(): Promise<void> {
    try {
      await fetchApi('/api/v1/auth/logout', { method: 'POST' });
    } finally {
      localStorage.removeItem('access_token');
    }
  },

  async getMe(): Promise<User> {
    return fetchApi<User>('/api/v1/auth/me');
  },
};
