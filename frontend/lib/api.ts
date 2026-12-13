import { clearSession, getToken } from "@/lib/auth"; 

// construct from GET /api/v1/auth/user
export type CurrentUser = {
    pk: number;
    username: string;
    first_name?: string;
    last_name?: string;
    is_staff: boolean;
}; 

export type Bike = {
    id: number;
    code: string;
    location: string;
    is_available: boolean;
    rented_by_me?: boolean;
    rented_by?: string | number | null;
    rented_by_name?: string | null;
    updated_at: string;
};

// type of errors listed below
export type FieldErrors = Record<string, string[]>;

// proces the .env file otherwise it will follow the hardcoded path
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";

// closed table for error messages in order to avoid exposure of backend errors
const MESSAGES: Record<number, string> = {
    0: " The server cannot be reached. Try again later",
    401:"Your session has expired. Please log in again", 
    403: "You are not allowed to do this",
    404: "The item no longer exists",
    429: "Too many requests. Wait a minute and retry",
}

// custom error exception with http and fieldErrors
export class ApiError extends Error {
    readonly status: number;
    readonly fieldErrors: FieldErrors;
    
    constructor(status: number, message: string, fieldErrors: FieldErrors = {}) {
        super(message);
        this.status = status;
        this.fieldErrors = fieldErrors;
    }
}

// 
type Options = {
    method?: "GET" | "POST" | "PATCH" | "DELETE"; // HTTP methods that apiFetch accepts; PATCH was added to update the user's name (PATCH /auth/user/)
    body?: Record<string, string>;
    token?: string | null;
};

// parameter path: `/${string}` oblige to use at compile-time an URL of API_BASE_URL. Typescript will blocks others third-party links
export async function apiFetch<T>(
    path: `/${string}`,
    options: Options = {},
): Promise<T> {
    // get the session token 
    const { method = "GET", body } = options;
    // 
    const token = options.token === undefined ? getToken() : options.token;
    const headers: Record<string, string> = { Accept: "application/json" };

    // set only Accept, Content-Type and Authorization: Token <key>
    if (body) headers["Content-Type"] = "application/json";
    if (token) headers.Authorization = `Token ${token}`;


    let response: Response;
    try {
        response = await fetch(`${API_BASE_URL}${path}`, {
            method,
            headers,
            body: body ? JSON.stringify(body) : undefined,
            // don't send and don't receive cookie cross-origin (CSRF security policy)
            credentials: "omit",
            // don't admin caching browser of authenticated response
            cache: "no-store",
            // if server reply is 3xx error abort request instead of sending token
            redirect: "error",
            // 10s timeout abort for busy requests 
            signal: AbortSignal.timeout(10_000),
    });
    // SECURITY FETCH OPTIONS
    // convert errors of network/timeout in API errr from the list above
    } catch {
        throw new ApiError(0, MESSAGES[0]);
    }
    // if an authenticated request receives 401 the token is revoked => clearSession() immediately
    if (response.status === 401 && token) clearSession();
    
    // convert all non 2xx error vifunction toApiError
    if (!response.ok) {
        const data: unknown = await response.json().catch(() => null);
        throw toApiError(response.status, data);
    }
    // if No content (delete) 
    if (response.status === 204) return undefined as T;
    return (await response.json()) as T;
}

// type-guard validation. of "data" before using as FieldErrors on 400
function toApiError(status: number, data: unknown): ApiError {
    // extracts details
    const detail =
        data &&
        typeof data === "object" &&
        "detail" in data &&
        typeof data.detail === "string"
            ? data.detail
            : null;
        
        // if fields or data are not valid
        if (status === 400) {
            return new ApiError(
                400,
                "Some fields are not valid",
                isFieldErrors(data) ? data : {},
            );
        }

        // on Conflict (double-rented or deleted bike)  
        if (status === 409) {
            return new ApiError(
                409,
                detail ?? "The bike changed state. Reload the list",
            );
        }

        // on others unknown errors return the default message
        return new ApiError(status, MESSAGES[status] ?? "Unexpected error. Try again");
}


function isFieldErrors(data: unknown): data is FieldErrors {
    return (
        !!data &&
        typeof data === "object" &&
        Object.values(data).every(
            (v) => Array.isArray(v) && v.every((m) => typeof m === "string"),
        )
    );
}

// on others unknown errors return the default message
export function errorMessage(error: unknown): string {
    return error instanceof ApiError
        ? error.message
        : "Unexpected error. Try again";
}

// if backend returns boolean rented_by_me it gives that otherwise it will returns a check on "bike.rented_by" with "user.pk" (if number) or "user.username" (if string)
export function isRentedByMe(
  bike: Bike,
  user: CurrentUser | null | undefined,
): boolean {
  // 1. if bike is free or none is logged-in it cannot be rented by me 
  if (bike.is_available || !user) {
    return false;
  }

  // 2. Security contract: backend sends directly yhe boolean rented_by_me 
  if (bike.rented_by_me !== undefined) {
    return bike.rented_by_me;
  }

  // 3. returns rented_by as number and user.pk 
  if (typeof bike.rented_by === "number") {
    return bike.rented_by === user.pk;
  }

  // 4. If STAFF/ADMIN rented_by contains username (expected "mario")
  if (typeof bike.rented_by === "string") {
    return bike.rented_by === user.username;
  }

  // if rented_by is null or not set means that the bike is rented by another user and not by myself
  return false;
}

