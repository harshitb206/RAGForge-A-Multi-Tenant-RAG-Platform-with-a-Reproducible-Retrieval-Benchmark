/**
 * Small fetch wrapper used by every service in src/services.
 *
 * Paths passed in already start with /api/v1, so NEXT_PUBLIC_API_URL must be
 * the server root (e.g. http://localhost:8000), not the /api/v1 prefix.
 */
export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

function errorMessage(data: unknown, fallback: string): string {
  if (data && typeof data === 'object') {
    const d = data as { detail?: unknown; message?: unknown };
    if (typeof d.detail === 'string') return d.detail;
    if (Array.isArray(d.detail)) {
      // FastAPI validation errors: [{ loc, msg, type }, ...]
      return d.detail
        .map((e) => (e && typeof e === 'object' && 'msg' in e ? String((e as { msg: unknown }).msg) : String(e)))
        .join('; ');
    }
    if (typeof d.message === 'string') return d.message;
  }
  return fallback;
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export async function fetchApi<T = any>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const token =
    typeof window !== 'undefined' ? localStorage.getItem('access_token') : null;

  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }
  if (token && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    credentials: 'include',
    ...options,
    headers,
  });

  if (response.status === 204) {
    return undefined as T;
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new ApiError(
      errorMessage(data, `Request failed (${response.status})`),
      response.status
    );
  }

  return data as T;
}