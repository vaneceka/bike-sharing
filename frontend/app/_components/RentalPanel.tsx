export default function RentalPanel() {
  return (
    <section className="w-full max-w-4xl mx-auto p-4">
      <h1 className="text-2xl font-semibold mb-4">Rentals</h1>
      <div className="overflow-x-auto rounded-box border border-base-300">
        <table className="table">
          <thead>
            <tr>
              <th>Code</th>
              <th>Location</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {/* TODO: rows from GET /api/v1/bikes/ when the backend is ready. */}
            <tr>
              <td colSpan={4} className="text-center text-base-content/60">
                No bikes to show yet.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  );
}
