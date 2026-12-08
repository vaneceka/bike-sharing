"use client";

import Link from "next/link";
import RentalPanel from "@/app/_components/RentalPanel";
import { useUser } from "@/lib/auth";

const DJANGO_ADMIN_URL =
  process.env.NEXT_PUBLIC_DJANGO_ADMIN_URL ?? "http://127.0.0.1:8000/admin-uC45f5/";

export default function Home() {
  const user = useUser();

  if (user === undefined) {
    return (
      <main className="flex flex-1 items-center justify-center">
        <span className="loading loading-spinner" aria-label="Loading" />
      </main>
    );
  }

  if (user === null) {
    return (
      <main className="flex-1">
        <div className="hero bg-base-200 min-h-96">
          <div className="hero-content text-center">
            <div className="max-w-md">
              <h1 className="text-5xl font-bold">Bike Sharing</h1>
              <p className="py-6">
                Find an available bike, rent it in one click and return it when you are done.
              </p>
              <Link href="/login" className="btn btn-primary">
                Login
              </Link>
            </div>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="flex-1">
      {user.is_staff && (
        <div className="w-full max-w-4xl mx-auto px-4 pt-4 flex justify-end">
          <a href={DJANGO_ADMIN_URL} className="btn">
            Django admin
          </a>
        </div>
      )}
      <RentalPanel />
    </main>
  );
}
