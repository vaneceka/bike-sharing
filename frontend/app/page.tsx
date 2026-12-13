"use client";

import Link from "next/link";
import RentalPanel from "@/app/_components/RentalPanel";
import { useUser } from "@/lib/auth";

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
      <RentalPanel />
    </main>
  );
}
