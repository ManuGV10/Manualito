import { API_URL } from "@/shared/utils/env";
import { useSessionStore } from "@/shared/store/session.store";

type Primitive = string | number | boolean;

type QueryParams = Record<string, Primitive | undefined>;

type RequestOptions = Omit<RequestInit, "body"> & {
  body?: BodyInit | object | null;
  query?: QueryParams;
};

export class ApiError extends Error {
  status: number;
  detail: string;

  constructor(status: number, detail: string) {
    super(detail);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

const buildUrl = (path: string, query?: QueryParams) => {
  const url = new URL(path, `${API_URL}/`);

  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value === undefined) {
        continue;
      }

      url.searchParams.set(key, String(value));
    }
  }

  return url.toString();
};

const normalizeBody = (body?: RequestOptions["body"]) => {
  if (body == null) {
    return undefined;
  }

  if (body instanceof FormData || typeof body === "string") {
    return body;
  }

  return JSON.stringify(body);
};

const normalizeHeaders = (body?: RequestOptions["body"], headers?: HeadersInit) => {
  const nextHeaders = new Headers(headers);
  const { mode, authToken, guestToken } = useSessionStore.getState();

  if (body != null && !(body instanceof FormData) && !nextHeaders.has("Content-Type")) {
    nextHeaders.set("Content-Type", "application/json");
  }

  if (mode === "authenticated" && authToken && !nextHeaders.has("Authorization")) {
    nextHeaders.set("Authorization", `Bearer ${authToken}`);
  }

  if (mode === "guest" && guestToken && !nextHeaders.has("X-Guest-Session")) {
    nextHeaders.set("X-Guest-Session", guestToken);
  }

  return nextHeaders;
};

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, headers, query, ...rest } = options;
  const url = buildUrl(path, query);

  let response: Response;

  try {
    response = await fetch(url, {
      ...rest,
      headers: normalizeHeaders(body, headers),
      body: normalizeBody(body),
    });
  } catch (error) {
    throw new Error(buildNetworkErrorMessage(url, error));
  }

  if (!response.ok) {
    const detail = await extractErrorMessage(response);

    if (
      response.status === 401 &&
      (detail === "Sesión invitada inválida o expirada." ||
        detail === "Token inválido o expirado.")
    ) {
      await useSessionStore.getState().clearSession();
    }

    throw new ApiError(response.status, detail);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

function buildNetworkErrorMessage(url: string, error: unknown) {
  const fallback =
    "No se pudo conectar con el backend. Revisa que FastAPI siga en marcha y que CORS permita el origen actual del navegador.";

  if (error instanceof Error && error.message) {
    return `${fallback} URL: ${url}. Detalle: ${error.message}`;
  }

  return `${fallback} URL: ${url}.`;
}

async function extractErrorMessage(response: Response) {
  const text = await response.text();

  if (!text) {
    return `Request failed with status ${response.status}`;
  }

  try {
    const parsed = JSON.parse(text) as { detail?: unknown };

    if (typeof parsed.detail === "string") {
      return parsed.detail;
    }

    if (Array.isArray(parsed.detail)) {
      return parsed.detail
        .map((item) => {
          if (typeof item === "string") {
            return item;
          }

          if (item && typeof item === "object") {
            const record = item as { msg?: string; loc?: Array<string | number> };
            const location = record.loc?.join(".") ?? "request";
            return `${location}: ${record.msg ?? JSON.stringify(item)}`;
          }

          return String(item);
        })
        .join(" | ");
    }

    if (parsed.detail && typeof parsed.detail === "object") {
      return JSON.stringify(parsed.detail);
    }

    return text;
  } catch {
    return text;
  }
}
