"use client"; // this page uses React state and browser APIs, so it must run in the browser

import { useRouter } from "next/navigation"; // hook to change page from code (used after a successful registration)
import { useState, type FormEvent } from "react"; // useState keeps values between renders; FormEvent is the type of the submit event
// helpers and types of our API client (lib/api.ts)
import {
  ApiError, // error class thrown by apiFetch: it carries the HTTP status and the field errors
  apiFetch, // the only function that talks to the Django API
  errorMessage, // turns any error into a safe message for the user
  type CurrentUser, // shape of the user returned by GET /auth/user/
  type FieldErrors, // shape of the validation errors: field name -> list of messages
} from "@/lib/api";
import { saveSession } from "@/lib/auth"; // stores token and user in sessionStorage (this is what "logged in" means for the GUI)

// page component that Next.js shows at the URL /register
export default function RegisterPage() {
  const router = useRouter(); // needed to send the user to the homepage after the registration
  // error list
  const [error, setError] = useState<string | null>(null); // general message shown in the red alert; null means no error
  // validation errors returned by Django for each field (HTTP 400)
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({}); // empty object means no field errors
  // set the pending stated of the form
  const [pending, setPending] = useState(false); // true while the request is running, used to disable the button

  // runs when the user submits the form
  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    // blocks the submit GET default in HTML form which will put passwords in clear in the URL
    event.preventDefault();
    const form = event.currentTarget; // keep the form in a variable: after an "await" event.currentTarget is empty
    const data = new FormData(form); // read the typed values without one React state for each input
    setError(null); // remove the old error before a new attempt
    setFieldErrors({}); // remove the old field errors before a new attempt
    setPending(true); // disable the button so the form cannot be sent twice

    // try: the requests below can fail (network down or data not valid)
    try {
      // calls POST /api/v1/auth/registration/ forcing token: null (anonymous call) and obtains "key" (HTTP 201)
      const { key } = await apiFetch<{ key: string }>("/auth/registration/", {
        method: "POST", // POST sends the data in the request body, never in the URL
        token: null, // the user has no token yet, so the call must be anonymous
        // JSON body with the six fields that the Django registration endpoint expects
        body: {
          first_name: String(data.get("first_name") ?? "").trim(), // first name, without spaces around it
          last_name: String(data.get("last_name") ?? "").trim(), // last name, without spaces around it
          username: String(data.get("username") ?? "").trim(), // remove spaces typed by mistake around the username
          email: String(data.get("email") ?? "").trim(), // the backend requires an email; spaces around it are removed
          // trim cannot be used on passwords because blank spaces maybe are wanted features
          password1: String(data.get("password1") ?? ""), // the new password, sent exactly as typed
          password2: String(data.get("password2") ?? ""), // the same password again: Django checks that the two are equal
        },
      });

      // same flow of the login page: read the user with the new key and save the session
      const user = await apiFetch<CurrentUser>("/auth/user/", { token: key }); // registration returns only the token, so we ask Django who the user is (pk, username, is_staff)
      saveSession({ token: key, user }); // now the user is logged in: the navbar and the protected pages read this session
      router.replace("/"); // go to the homepage; "replace" removes /register from the history, so Back does not return to the form
    } catch (err) { // runs only if one of the requests above failed
      if (err instanceof ApiError) setFieldErrors(err.fieldErrors); // on HTTP 400 show which field is wrong (for example a weak password)
      setError(errorMessage(err)); // show a general and safe message in the red alert
    } finally { // runs in both cases, success and error
      // empty the password inputs value in DOM, also on success: after router.replace Next.js keeps this page hidden in the DOM
      for (const name of ["password1", "password2"]) { // do the same cleanup for both password inputs
        const input = form.elements.namedItem(name); // find the input inside the form by its name
        if (input instanceof HTMLInputElement) input.value = ""; // clear it, so the password does not stay readable in the page
      }
      setPending(false); // the request is finished: enable the button again
    }
  }

  // what the page shows
  return (
    // main area of the page: the flex classes put the card in the center, p-4 adds space on small screens
    <main className="flex flex-1 items-center justify-center p-4">
      {/* daisyUI card with a border and a small max width, so the form stays narrow and easy to read */}
      <div className="card card-border bg-base-100 w-full max-w-sm">
        {/* the form: onSubmit calls our handler instead of the default browser submit */}
        <form className="card-body" onSubmit={handleSubmit}>
          {/* page title, it tells users which page they are on */}
          <h1 className="card-title">Register</h1>

          {/* show the alert only when there is an error message */}
          {error && (
            // ALERT BANNER BY DAISY-UI
            // role="alert" makes screen readers read the error aloud
            <div role="alert" className="alert alert-error alert-soft">
              {/* React escapes this text, so a message can never inject HTML (XSS protection) */}
              <span>{error}</span>
            </div>
          )}
          {/* one line for each field that Django rejected */}
          {Object.entries(fieldErrors).map(([field, messages]) => (
            // key lets React tell the lines apart; text-error makes the text red
            <p key={field} className="w-full text-error text-sm">
              {/* field name followed by its messages, joined in one sentence */}
              {field}: {messages.join(" ")}
            </p>
          ))}

          {/* fieldset groups the first name label with its input */}
          <fieldset className="fieldset">
            {/* visible label of the input */}
            <legend className="fieldset-legend">First name</legend>
            {/* text box where the user types the first name */}
            <input
              type="text" // normal text input
              name="first_name" // the name that FormData uses to read the value
              className="input w-full" // daisyUI input style, as wide as the card
              autoComplete="given-name" // lets the browser suggest the user's first name
              maxLength={150} // VARCHAR limits of auth_user in Django
              required // we ask the name at sign-up, so the browser blocks the submit if the field is empty
            />
          </fieldset>

          {/* fieldset groups the last name label with its input */}
          <fieldset className="fieldset">
            {/* visible label of the input */}
            <legend className="fieldset-legend">Last name</legend>
            {/* text box where the user types the last name */}
            <input
              type="text" // normal text input
              name="last_name" // the name that FormData uses to read the value
              className="input w-full" // daisyUI input style, as wide as the card
              autoComplete="family-name" // lets the browser suggest the user's last name
              maxLength={150} // VARCHAR limits of auth_user in Django
              required // we ask the name at sign-up, so the browser blocks the submit if the field is empty
            />
          </fieldset>

          {/* fieldset groups one label with its input (daisyUI style) */}
          <fieldset className="fieldset">
            {/* visible label of the input */}
            <legend className="fieldset-legend">Username</legend>
            {/* text box where the user types the username */}
            <input
              type="text" // normal text input
              name="username" // the name that FormData uses to read the value
              className="input w-full" // daisyUI input style, as wide as the card
              autoComplete="username" // lets the browser and password managers fill or save the username
              maxLength={150} // VARCHAR limits of auth_user in Django
              required // the browser blocks the submit if the field is empty
            />
          </fieldset>

          {/* fieldset groups the email label with its input */}
          <fieldset className="fieldset">
            {/* visible label of the input */}
            <legend className="fieldset-legend">Email</legend>
            {/* text box where the user types the email */}
            <input
              type="email" // the browser checks the email format before sending
              name="email" // the name that FormData uses to read the value
              className="input w-full" // daisyUI input style, as wide as the card
              autoComplete="email" // lets the browser suggest the user's email
              maxLength={254} // VARCHAR limits of auth_user in Django
              required // the backend refuses a registration without email, so we ask for it here too
            />
          </fieldset>

          {/* fieldset groups the password label with its input */}
          <fieldset className="fieldset">
            {/* visible label of the input */}
            <legend className="fieldset-legend">Password</legend>
            {/* text box where the user types the new password */}
            <input
              type="password" // hides the typed characters on the screen
              name="password1" // the field name that the Django endpoint expects
              className="input w-full" // daisyUI input style, as wide as the card
              autoComplete="new-password" // tells password managers this is a new password: do not fill an old one, offer to save it
              maxLength={128} // VARCHAR limits of auth_user in Django
              required // the browser blocks the submit if the field is empty
            />
          </fieldset>

          {/* fieldset groups the second password label with its input */}
          <fieldset className="fieldset">
            {/* visible label of the input */}
            <legend className="fieldset-legend">Repeat password</legend>
            {/* text box where the user types the password again, to catch typing mistakes */}
            <input
              type="password" // hides the typed characters on the screen
              name="password2" // the field name that the Django endpoint expects
              className="input w-full" // daisyUI input style, as wide as the card
              autoComplete="new-password" // same as above: this is a new password, not a saved one
              maxLength={128} // VARCHAR limits of auth_user in Django
              required // the browser blocks the submit if the field is empty
            />
          </fieldset>

          {/* container of the form button; mt-4 adds space above it */}
          <div className="card-actions mt-4">
            {/* button that sends the form */}
            <button
              type="submit" // a click (or the Enter key) starts onSubmit
              className="btn btn-primary btn-block" // daisyUI main button, as wide as the card
              disabled={pending} //while pending disable button to prevent sending loops
            >
              {/* small spinner shown only while the request runs, so the user knows to wait */}
              {pending && <span className="loading loading-spinner" />}
              {/* text of the button */}
              Register
            </button>
          </div>
        </form>
      </div>
    </main>
  );
}
