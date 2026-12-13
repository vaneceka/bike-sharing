"use client"; // we are using API browser via window e sessionStorage

import { useMemo, useSyncExternalStore } from "react";
import type { CurrentUser } from "@/lib/api"; // best to use import type because we can mitigate runtime cycle between auth.ts and api.ts

export type Session = { token: string; user: CurrentUser };

const STORAGE_KEY = "session"; // using sessionStorage instead of localStorage limits the token's lifetime to a single tab of the browser
const CHANGE_EVENT = "session-change"; // standard event "storage" of browser happens only between different tabs 

function notify (){
  window.dispatchEvent(new Event(CHANGE_EVENT));
}

// Write and remove JSON session in sessionStorage and invoke function notify()
export function saveSession (session: Session) {
  sessionStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  notify();
}

export function clearSession (){
  sessionStorage.removeItem(STORAGE_KEY);
  notify();
}

// return token validated by parse() function or null if corrupted
export function getToken(): string | null {
  return parse(sessionStorage.getItem(STORAGE_KEY))?.token ?? null;
}

// function parse that will manage input as "insecure data" 
function parse(raw: string | null): Session | null {
  // if empty or different from string return null
  if (!raw) return null;

  // protect JSON.parse with try and catch to avoid UI unespected crash
  try {
    const v = JSON.parse(raw);
    
  // verify all types and using regex "/^[0-9a-f]{40}" ensure that it is a string with 40 chars (native format of rest_framework.authtoken)
    const ok = 
      typeof v?.token ==="string" &&
      /^[0-9a-f]{40}$/.test(v.token) &&
      // django json
      typeof v.user?.pk === "number" &&
      // django json
      typeof v.user?.username === "string" &&
      (v.user.first_name === undefined || typeof v.user.first_name === "string") &&
      (v.user.last_name === undefined || typeof v.user.last_name === "string") &&
      // django json
      typeof v.user?.is_staff === "boolean";
    return ok ? (v as Session) : null;
  } 
  
  catch {
    return null;
  }
}

// handles all changes cross-tab (with "storage") and intra-tab changes using CHANGE_EVENT
function subscribe(onChange: () => void) {
  
  window.addEventListener("storage", onChange);
  window.addEventListener(CHANGE_EVENT, onChange);
  
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(CHANGE_EVENT, onChange);
  };

}


export function useSession(): Session | null | undefined {
  const raw = useSyncExternalStore(
    subscribe,
    () => sessionStorage.getItem(STORAGE_KEY),
  // it pass undefined so if during static pre-rendering of Nextjs (cacheComponents:True) the server renders undefined instead of an error without error 
    () => undefined,
  );
  // useMemo help us to prevent to execute parse if string is not mutated - WELL COMPUTING: don't do the same calculation you did just before!! 
  return useMemo(() => (raw === undefined ? undefined : parse(raw)), [raw]);
}

// this function reflects "session" only on the CurrentUser 
export function useUser() : CurrentUser | null | undefined {
  const session = useSession();
  return session === undefined ? undefined : (session?.user ?? null); 
}
