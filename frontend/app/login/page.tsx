"use client";

import type { FormEvent } from "react";

export default function LoginPage() {
  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    // Prevents a GET submit, which would put the password in the URL.
    event.preventDefault();
    // TODO: POST /api/v1/auth/token/ when the backend is ready.
  }

  return (
    <main className="flex flex-1 items-center justify-center p-4">
      <div className="card card-border bg-base-100 w-full max-w-sm">
        <form className="card-body" onSubmit={handleSubmit}>
          <h1 className="card-title">Login</h1>

          <fieldset className="fieldset">
            <legend className="fieldset-legend">Username</legend>
            <input
              type="text"
              name="username"
              className="input w-full"
              autoComplete="username"
              maxLength={150}
              required
            />
          </fieldset>

          <fieldset className="fieldset">
            <legend className="fieldset-legend">Password</legend>
            <input
              type="password"
              name="password"
              className="input w-full"
              autoComplete="current-password"
              required
            />
          </fieldset>

          <div className="card-actions mt-4">
            <button type="submit" className="btn btn-primary btn-block">
              Login
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}
