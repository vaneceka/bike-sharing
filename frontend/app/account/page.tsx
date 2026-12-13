"use client"; // this page uses React state and browser APIs, so it must run in the browser

import { useState, type FormEvent } from "react"; // useState keeps values between renders; FormEvent is the type of the submit event
import RequireAuth from "@/app/_components/RequireAuth"; // wrapper that sends guests to /login
// helpers and types of our API client (lib/api.ts)
import {
  ApiError, // error class thrown by apiFetch: it carries the HTTP status and the field errors
  apiFetch, // the only function that talks to the Django API
  errorMessage, // turns any error into a safe message for the user
  type CurrentUser, // shape of the user returned by /auth/user/
  type FieldErrors, // shape of the validation errors: field name -> list of messages
} from "@/lib/api";
import { getToken, saveSession, useUser } from "@/lib/auth"; // getToken reads the current token, saveSession updates the stored session, useUser gives the logged-in user

// page component that Next.js shows at the URL /account
export default function AccountPage() {
  // what the page shows
  return (
    // main area of the page, with the same layout classes of the rentals page
    <main className="flex flex-1 flex-col">
      {/* only logged-in users see the forms: guests go to /login (this is only UX, the real check is done by Django) */}
      <RequireAuth>
        {/* the forms are in their own component, so they are created only when a user exists */}
        <AccountForms />
      </RequireAuth>
    </main>
  );
}

// content of the page: one form for the name and one form for the password
function AccountForms() {
  const user = useUser(); // the logged-in user, needed to pre-fill the name inputs
  // error list
  const [error, setError] = useState<string | null>(null); // general message shown in the red alert; null means no error
  // confirmation shown after a successful request
  const [notice, setNotice] = useState<string | null>(null); // message shown in the green alert; null means nothing to show
  // validation errors returned by Django for each field (HTTP 400)
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({}); // empty object means no field errors
  // while pending both submit buttons are disabled
  const [pending, setPending] = useState(false); // true while a request is running

  // wrapper shared by the two forms: "request" returns the confirmation message
  async function run(request: () => Promise<string>) {
    setError(null); // remove the old error before a new attempt
    setNotice(null); // remove the old confirmation, so it is not shown next to a new error
    setFieldErrors({}); // remove the old field errors before a new attempt
    setPending(true); // disable both buttons so a form cannot be sent twice
    // try: the request can fail (network down or data not valid)
    try {
      setNotice(await request()); // wait for the request, then show the confirmation message it returns
    } catch (err) { // runs only if the request failed
      if (err instanceof ApiError) setFieldErrors(err.fieldErrors); // on HTTP 400 show which field is wrong
      setError(errorMessage(err)); // show a general and safe message in the red alert
    } finally { // runs in both cases, success and error
      setPending(false); // the request is finished: enable the buttons again
    }
  }

  // runs when the user submits the name form
  function saveName(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); // stop the default browser submit, which would reload the page and put the values in the URL
    const data = new FormData(event.currentTarget); // read the typed values now, before any "await"
    // send the request through the shared wrapper, which handles errors and the pending state
    run(async () => {
      // PATCH only first_name and last_name: Django would change also "username" if it was sent
      const updated = await apiFetch<CurrentUser>("/auth/user/", {
        method: "PATCH", // PATCH changes only the fields we send and leaves the others as they are
        // JSON body with the only two fields the user can edit here
        body: {
          first_name: String(data.get("first_name") ?? "").trim(), // new first name, without spaces around it
          last_name: String(data.get("last_name") ?? "").trim(), // new last name, without spaces around it
        },
      });
      // refresh the session so the navbar shows the new name
      const token = getToken(); // the token did not change: we read it to save it again with the new user
      if (token) saveSession({ token, user: updated }); // store the user returned by Django (the server value, not what was typed)
      return "Name updated."; // confirmation message for the green alert
    });
  }

  // runs when the user submits the password form
  function changePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); // stop the default browser submit, which would put the passwords in the URL
    const form = event.currentTarget; // keep the form in a variable: we must reset it after the request
    const data = new FormData(form); // read the typed values now, before any "await"
    // send the request through the shared wrapper, which handles errors and the pending state
    run(async () => {
      // POST /api/v1/auth/password/change/: Django checks that the two passwords match and follow its password rules
      await apiFetch("/auth/password/change/", {
        method: "POST", // POST sends the passwords in the request body, never in the URL
        // JSON body with the two fields that the endpoint expects
        body: {
          // trim cannot be used on passwords because blank spaces maybe are wanted features
          new_password1: String(data.get("new_password1") ?? ""), // the new password, sent exactly as typed
          new_password2: String(data.get("new_password2") ?? ""), // the new password again: Django checks that the two are equal
        },
      });
      return "Password changed."; // confirmation message for the green alert
      // empty the password inputs value in DOM, also when the request fails
    }).finally(() => form.reset()); // reset clears both inputs, so the passwords do not stay readable in the page
  }

  // what the component shows
  return (
    // narrow column in the center of the page (max-w-sm), with some padding
    <section className="w-full max-w-sm mx-auto p-4">
      {/* page title, it tells users which page they are on */}
      <h1 className="text-2xl font-semibold mb-4">Account</h1>

      {/* red alert, shown only when there is an error message */}
      {error && (
        // role="alert" makes screen readers read the error aloud
        <div role="alert" className="alert alert-error alert-soft mb-4">
          {/* React escapes this text, so a message can never inject HTML (XSS protection) */}
          <span>{error}</span>
        </div>
      )}
      {/* green alert, shown only after a successful request */}
      {notice && (
        // role="status" makes screen readers read the confirmation without interrupting the user
        <div role="status" className="alert alert-success alert-soft mb-4">
          {/* the confirmation text returned by the form handler */}
          <span>{notice}</span>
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

      {/* first form: change first name and last name */}
      <form onSubmit={saveName}>
        {/* fieldset groups one label with its input (daisyUI style) */}
        <fieldset className="fieldset">
          {/* visible label of the input */}
          <legend className="fieldset-legend">First name</legend>
          {/* text box where the user types the first name */}
          <input
            type="text" // normal text input
            name="first_name" // the name that FormData uses to read the value
            className="input w-full" // daisyUI input style, as wide as the column
            autoComplete="given-name" // lets the browser suggest the user's first name
            defaultValue={user?.first_name ?? ""} // start with the current first name; empty if the user has none
            maxLength={150} // VARCHAR limits of auth_user in Django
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
            className="input w-full" // daisyUI input style, as wide as the column
            autoComplete="family-name" // lets the browser suggest the user's last name
            defaultValue={user?.last_name ?? ""} // start with the current last name; empty if the user has none
            maxLength={150} // VARCHAR limits of auth_user in Django
          />
        </fieldset>

        {/* button that sends the name form; disabled while a request runs, so it cannot be sent twice */}
        <button type="submit" className="btn btn-primary mt-4" disabled={pending}>
          {/* text of the button */}
          Save name
        </button>
      </form>

      {/* second form: change the password; mt-8 separates it from the name form */}
      <form onSubmit={changePassword} className="mt-8">
        {/* fieldset groups the password label with its input */}
        <fieldset className="fieldset">
          {/* visible label of the input */}
          <legend className="fieldset-legend">New password</legend>
          {/* text box where the user types the new password */}
          <input
            type="password" // hides the typed characters on the screen
            name="new_password1" // the field name that the Django endpoint expects
            className="input w-full" // daisyUI input style, as wide as the column
            autoComplete="new-password" // tells password managers this is a new password: do not fill the old one, offer to save it
            maxLength={128} // VARCHAR limits of auth_user in Django
            required // the browser blocks the submit if the field is empty
          />
        </fieldset>

        {/* fieldset groups the second password label with its input */}
        <fieldset className="fieldset">
          {/* visible label of the input */}
          <legend className="fieldset-legend">Repeat new password</legend>
          {/* text box where the user types the new password again, to catch typing mistakes */}
          <input
            type="password" // hides the typed characters on the screen
            name="new_password2" // the field name that the Django endpoint expects
            className="input w-full" // daisyUI input style, as wide as the column
            autoComplete="new-password" // same as above: this is a new password, not a saved one
            maxLength={128} // VARCHAR limits of auth_user in Django
            required // the browser blocks the submit if the field is empty
          />
        </fieldset>

        {/* button that sends the password form; disabled while a request runs, so it cannot be sent twice */}
        <button type="submit" className="btn btn-primary mt-4" disabled={pending}>
          {/* text of the button */}
          Change password
        </button>
      </form>
    </section>
  );
}
