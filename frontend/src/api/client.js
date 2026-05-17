const DEFAULT_API_BASE = `${window.location.origin}/api`;

export class ApiError extends Error {
  constructor(message, { status, detail } = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status || 0;
    this.detail = detail || message;
  }
}

export function getApiBase() {
  return window.__API_BASE_URL__ || DEFAULT_API_BASE;
}

export async function request(path, options = {}) {
  const response = await fetch(`${getApiBase()}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {}),
    },
    ...options,
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch (error) {
    payload = null;
  }

  if (!response.ok) {
    const detail = payload && payload.detail ? payload.detail : 'Erro ao comunicar com a API';
    const message = Array.isArray(detail) ? detail.join(', ') : detail;
    throw new ApiError(message, { status: response.status, detail });
  }

  return payload;
}
