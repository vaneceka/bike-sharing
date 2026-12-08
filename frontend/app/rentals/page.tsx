import RentalPanel from "@/app/_components/RentalPanel";
import RequireAuth from "@/app/_components/RequireAuth";

export default function RentalsPage() {
  return (
    <main className="flex flex-1 flex-col">
      <RequireAuth>
        <RentalPanel />
      </RequireAuth>
    </main>
  );
}