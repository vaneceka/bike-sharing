"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { apiFetch, type CurrentUser } from "@/lib/api";
import { clearSession, getToken, saveSession, useSession } from "@/lib/auth";


export default function AuthNav() {
  const session = useSession();
  const router = useRouter();

  useEffect(() => {
    // each new loading of the app if there exists a token in "sessionStorage", that re-reads /auth/user from Django.
    const token = getToken();
    // if role is_staff is revoked (or falsified by the user in the console of the browser) its realligned to the server value
    if (!token) return;
    apiFetch<CurrentUser>("/auth/user/")
      .then((user) => saveSession({ token, user }))
      // if token is not valid then apiFetch will clear the session with catch()
      .catch(() => undefined);
  }, []);

  
  async function logout() {
    // function that calls POST /auth/logout/ to delete token from table authtoken_token in SQLite
    await apiFetch("/auth/logout/", { method: "POST" }).catch(() => undefined);
    // if internet fails the function .catch() will clearSession() in the browser
    clearSession();
    // redirects to /login page after logout
    router.replace("/login");
  }

  return (
    <ul className="menu menu-horizontal px-1">
      {session === null && (
        <li>
          <Link href="/login">Login</Link>
        </li>
      )}
      <li>
        <Link href="/rentals">Rentals</Link>
      </li>
      {session && (
        <li>
          <button type="button" onClick={logout}>
            Logout
          </button>
        </li>
      )}
    </ul>
  );
}