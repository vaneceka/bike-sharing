"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect } from "react";
import { apiFetch, type CurrentUser } from "@/lib/api";
import { clearSession, getToken, saveSession, useSession } from "@/lib/auth";


const DJANGO_ADMIN_URL =
  process.env.NEXT_PUBLIC_DJANGO_ADMIN_URL ?? "http://127.0.0.1:8000/admin-uC45f5/";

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
    <ul className="menu menu-horizontal items-center px-1">
      {session === null && (
        <li>
          <Link href="/login">Login</Link>
        </li>
      )}
      {/* show Register only to guests (session === null): a logged-in user already has an account */}
      {session === null && (
        // every entry of the daisyUI menu must be inside an <li>
        <li>
          {/* link to the registration page; Link changes page without a full reload */}
          <Link href="/register">Register</Link>
        </li>
      )}
      {session && (
        <li>
          <Link href="/rentals">Rentals</Link>
        </li>
      )}
      {/* show Account only to logged-in users: the page needs a session to work */}
      {session && (
        // every entry of the daisyUI menu must be inside an <li>
        <li>
          {/* link to the account page, where the user changes name and password */}
          <Link href="/account">Account</Link>
        </li>
      )}
      {session?.user.is_staff && (
        <li>
          <a href={DJANGO_ADMIN_URL}>Django admin</a>
        </li>
      )}
      {session && (
        <li>
          <button type="button" onClick={logout}>
            Logout
          </button>
        </li>
      )}
      {session && (
        <li className="menu-title self-center border-l border-base-content/15 text-left leading-tight text-base-content">
          <bdi>{[session.user.first_name, session.user.last_name].join(" ").trim() || session.user.username}</bdi>
          <small className="font-normal text-base-content/70">
            {session.user.is_staff ? "Staff" : "Customer"}
          </small>
        </li>
      )}
    </ul>
  );
}
