"use client";

import { useMemo, useSyncExternalStore } from "react";

export type User = { username: string; isStaff: boolean };

// The login flow (POST /api/v1/auth/token/) is not implemented yet.
// It will store the logged-in user under this sessionStorage key.
const STORAGE_KEY = "user";

function subscribe(onChange: () => void) {
  window.addEventListener("storage", onChange);
  return () => window.removeEventListener("storage", onChange);
}

// undefined: not known yet (server render), null: nobody is logged in.
export function useUser(): User | null | undefined {
  const raw = useSyncExternalStore(
    subscribe,
    () => sessionStorage.getItem(STORAGE_KEY),
    () => undefined,
  );
  return useMemo(() => {
    if (raw === undefined) return undefined;
    return raw ? (JSON.parse(raw) as User) : null;
  }, [raw]);
}
