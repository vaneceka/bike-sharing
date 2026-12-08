"use client";

import { useRouter } from "next/navigation";
import { useEffect, type ReactNode } from "react";
import { useUser } from "@/lib/auth";

export default function RequireAuth({ children }: { children: ReactNode }) {
  const user = useUser();
  const router = useRouter();

  useEffect(() => {
    // if after reading sessionStorage the user results not authenticated (user == null) and redirects to "/login" page
    if (user === null) router.replace("/login");
  }, [user, router]);

  // if user is undefined (SSR) or null shows a loading-spinner and doesn't mount child components
  if (!user) {
    return (
      <div className="flex flex-1 items-center justify-center">
        <span className="loading loading-spinner" aria-label="Loading" />
      </div>
    );
  }

  // returns children on with user in session
  return children;
}
