/**
 * Allows the API client to read the current project id for the X-Project-Id header
 * without importing React context. Set by ProjectProvider.
 */
let getProjectId: (() => string | null) | null = null;

export function setProjectIdGetter(fn: () => string | null): void {
  getProjectId = fn;
}

export function getProjectIdForHeader(): string | null {
  return getProjectId?.() ?? null;
}
