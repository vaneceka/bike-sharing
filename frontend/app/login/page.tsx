"use client";

import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { ApiError, apiFetch, errorMessage, type CurrentUser } from "@/lib/api";
import { saveSession } from "@/lib/auth";


export default function LoginPage() {
  const router = useRouter();
  // error list
  const [error, setError] = useState<string | null>(null);

  // set the pending stated of the form
  const [pending, setPending] = useState(false);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    // blocks the submit GET default in HTML form which will put password in clear in the URL
    event.preventDefault();
    
    // extracts values FormData without saving in ReactState for each input
    const form = event.currentTarget;
    
    // setup new form
    const data = new FormData(form);
    
    // clears all previous errors (eventuali)
    setError(null);
    // set pending form
    setPending(true);

    try {
      // calls POST /api/v1/auth/login/ forcing token: null (anonymous call) and obtains "key"
      // api Fetch merges API_BASE_URL with "/auth/login" and if credentials are valid, DJANGO gives HTTP 200 with a key JSON
      // for security we will use POST for login auth so credents are sent in JSON body of response and never in the URL 
      const { key } = await apiFetch<{ key: string }>("/auth/login/", {
        method: "POST",
        token: null,
        body: {
          // trim the username (removes blank spaces at the end or beginning of the input)
          // the statement " {?? ""} " means that if the username is null it will be transformed into an empty string 
          username: String(data.get("username") ?? "").trim(),
          // trim cannot be used on passwords because blank spaces maybe are wanted features
          password: String(data.get("password") ?? ""),
        },
      });

      
      const user = await apiFetch<CurrentUser>("/auth/user/", { token: key });
      // use key to interrogate GET "/get/api/v1/auth/user/" and read pk, username and is_staff
      // save all with savesession()) 
      saveSession({ token: key, user });
      // go to home with 'router.replace'
      router.replace("/");
    } catch (err) {
      // on error message returns
      setError(
        err instanceof ApiError && err.status === 400
          ? "Invalid username or password." //blocks user enumeration 
          : errorMessage(err),
      );
    } finally { // runs in both cases, success and error, so the cleanup below always happens
      // also on success: after router.replace Next.js keeps this page hidden in the DOM
      const password = form.elements.namedItem("password"); // find the password input inside the form by its name
      if (password instanceof HTMLInputElement) password.value = ""; // empty the password input value in DOM
      setPending(false);
    }
  }

  return (
    <main className="flex flex-1 items-center justify-center p-4">
      <div className="card card-border bg-base-100 w-full max-w-sm">
        <form className="card-body" onSubmit={handleSubmit}>
          <h1 className="card-title">Login</h1>

        
          {error && (
            // ALERT BANNER BY DAISY-UI
            <div role="alert" className="alert alert-error alert-soft">
              <span>{error}</span>
            </div>
          )}

          <fieldset className="fieldset">
            <legend className="fieldset-legend">Username</legend>
            <input
              type="text"
              name="username"
              className="input w-full"
              autoComplete="username"
              maxLength={150} // VARCHAR limits of auth_user in Django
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
              maxLength={128} // VARCHAR limits of auth_user in Django
              required
            />
          </fieldset>

          <div className="card-actions mt-4">
            <button
              type="submit"
              className="btn btn-primary btn-block"
              disabled={pending} //while pending disable button to prevent sending loops
            >
              {pending && <span className="loading loading-spinner" />}
              Login
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}