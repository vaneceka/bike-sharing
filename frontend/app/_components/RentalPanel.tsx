"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import {
  ApiError,
  apiFetch,
  errorMessage,
  isRentedByMe,
  type Bike,
  type FieldErrors,
} from "@/lib/api";
import { useUser } from "@/lib/auth";

// same pattern of the regex in django validator (validate_bike_code) its useful only for admin visual error
const CODE_PATTERN = "BK-[0-9]{3,6}";

export default function RentalPanel() {
  const user = useUser();
  //bool flag used to show/hide form of user creation and delete button
  const isStaff = user?.is_staff === true;
  // list of bikes
  const [bikes, setBikes] = useState<Bike[]>([]);
  // list of error
  const [error, setError] = useState<string | null>(null);
  // ID of a bike involved now in an operation (such as rent, return or delete)
  const [busyId, setBusyId] = useState<number | null>(null); // until busyId !== null all buttons are disabled to prevent race condition / double rents
  // when not null it opens the model for confirm delete
  const [toDelete, setToDelete] = useState<Bike | null>(null);
  // specific validation errors on fields code and location
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});

  const load = useCallback(async () => {
    try {
      // get /api/v1/bikes
      setBikes(await apiFetch<Bike[]>("/bikes/"));
      // refresh previous error
      setError(null);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, []);

  useEffect(() => {
    // first aync fetch following the rule path of ESLint React 19 `react-hooks/set-state-in-effect`
    const first = setTimeout(load, 0);

    // updates availability of bikes every 15s
    const timer = setInterval(load, 15_000);
    return () => {
      clearTimeout(first);
      clearInterval(timer);
    };
  }, [load]);

  // wrapper function for a variation on a bike *rent, return, delete)
  async function run(bikeId: number, request: () => Promise<unknown>) {
    setBusyId(bikeId);
    try {
      await request();
    } catch (err) {
      // catch every error (eg. another rented the same bike before) 
      setError(errorMessage(err));
    } finally {
      setBusyId(null);
      // reloads the bike list from the server
      await load();
    }
  }

  // handler admin form for 'ADD BIKE' function
  async function createBike(event: FormEvent<HTMLFormElement>) {
    // prevent default submit
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setFieldErrors({});
    try {
      // POST only code and location because BikeSerializer of django rejects with error 400 each unknown error
      await apiFetch<Bike>("/bikes/", {
        method: "POST",
        body: {
          code: String(data.get("code") ?? "").trim(),
          location: String(data.get("location") ?? "").trim(),
        },
      });
      //if response is 201 (created) it resets the form 
      form.reset();
      await load();
      //otherwise extracts the error
    } catch (err) {
      if (err instanceof ApiError) setFieldErrors(err.fieldErrors);
      setError(errorMessage(err));
    }
  }

  return (
    <section className="w-full max-w-4xl mx-auto p-4">
      <h1 className="text-2xl font-semibold mb-4">Rentals</h1>

      {error && (
        <div role="alert" className="alert alert-error alert-soft mb-4">
          <span>{error}</span>
        </div>
      )}

      {/* FORM VISIBLE ONLY BY ADMIN/STAFF */}
      {isStaff && (
        <form
          onSubmit={createBike}
          className="flex flex-col sm:flex-row flex-wrap gap-2 mb-4"
        >
          <input
            name="code"
            className="input"
            placeholder="BK-001"
            pattern={CODE_PATTERN}
            maxLength={16} // as set in /bikes/models.py
            required
            aria-label="Bike code"
          />
          <input
            name="location"
            className="input"
            placeholder="Location"
            maxLength={100} // as set in /bikes/models.py
            required
            aria-label="Location"
          />
          <button type="submit" className="btn btn-primary">
            Add bike
          </button>
          {Object.entries(fieldErrors).map(([field, messages]) => (
            <p key={field} className="w-full text-error text-sm">
              {field}: {messages.join(" ")}
            </p>
          ))}
        </form>
      )}

      <div className="overflow-x-auto rounded-box border border-base-300">
        <table className="table">
          <thead>
            <tr>
              <th>Code</th>
              <th>Location</th>
              <th>Status</th>
              {isStaff && <th>Rented by</th>}
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {bikes.length === 0 && (
              <tr>
                <td colSpan={isStaff ? 5 : 4} className="text-center text-base-content/60">
                  No bikes to show yet.
                </td>
              </tr>
            )}
            {bikes.map((bike) => {
              const mine = isRentedByMe(bike, user);
              return (
                <tr key={bike.id}>
                  <td>{bike.code}</td>
                  <td>{bike.location}</td>
                  <td>
                    <span
                      className={`badge whitespace-nowrap ${
                        bike.is_available ? "badge-success" : "badge-warning"
                      }`}
                    >
                      {bike.is_available
                        ? "Available"
                        : mine
                          ? "Rented by you"
                          : "Rented"}
                    </span>
                  </td>
                  {isStaff && (
                    <td className="max-w-56 wrap-anywhere">
                      {bike.rented_by_name ?? <span className="text-base-content/40">—</span>}
                    </td>
                  )}
                  
                  <td className="flex gap-2">
                    
                    {/* RENT BIKE BUTTON  */}
                    {bike.is_available && (
                      <button
                        type="button"
                        className="btn btn-sm"
                        disabled={busyId !== null}
                        onClick={() =>
                          run(bike.id, () =>
                            apiFetch(`/bikes/${bike.id}/rent/`, {
                              method: "POST",
                            }),
                          )
                        }
                      >
                        Rent
                      </button>
                    )}
                     {/* RETURN RENTED BIKE BUTTON  */}
                    {!bike.is_available && (mine || isStaff) && (
                    
                      <button
                        type="button"
                        className="btn btn-sm"
                        disabled={busyId !== null}
                        onClick={() =>
                          run(bike.id, () =>
                            apiFetch(`/bikes/${bike.id}/return/`, {
                              method: "POST",
                            }),
                          )
                        }
                      >
                        Return
                      </button>
                    )}
                    
                    
                    {/* CHECK FOR IS STAFF AND BIKE IS AVAILABLE BECAUSE RENTED BIKES CANNOT BE DELETED */}
                    {/*  DELETE BIKE BUTTON  */}
                    {isStaff && bike.is_available && (
                       
                      <button
                        type="button"
                        className="btn btn-sm btn-error btn-outline"
                        disabled={busyId !== null}
                        onClick={() => setToDelete(bike)}
                      >
                        Delete
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/*  DELETE MODAL CONFIRMATION */}
      {toDelete && (
        <div className="modal modal-open" role="dialog" aria-modal="true">
          <div className="modal-box">
            <h3 className="text-lg font-bold">Delete {toDelete.code}?</h3>
            <p className="py-4">This cannot be undone.</p>
            <div className="modal-action">
              <button
                type="button"
                className="btn"
                onClick={() => setToDelete(null)}
              >
                Cancel
              </button>
              <button
                type="button"
                className="btn btn-error"
                onClick={() => {
                  const bike = toDelete;
                  setToDelete(null);
                  run(bike.id, () =>
                    apiFetch(`/bikes/${bike.id}/`, { method: "DELETE" }),
                  );
                }}
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
