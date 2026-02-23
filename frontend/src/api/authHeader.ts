/**
 * Lets the API client attach the current auth token without importing React context.
 * Set by AuthProvider.
 */
let getToken: (() => string | null) | null = null;

export function setAuthTokenGetter(fn: () => string | null): void {
  getToken = fn;
}

export function getAuthToken(): string | null {
  return getToken?.() ?? null;
}
