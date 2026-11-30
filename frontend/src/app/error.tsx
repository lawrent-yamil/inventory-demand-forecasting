"use client";

export default function Error({ error, reset }: { error: Error; reset: () => void }) {
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 p-6">
      <h2 className="font-medium text-red-800">Something went wrong</h2>
      <p className="mt-1 text-sm text-red-700">
        {error.message || "The API could not be reached. Check that the backend is running."}
      </p>
      <button
        onClick={reset}
        className="mt-4 rounded-md bg-red-700 px-3 py-1.5 text-sm text-white hover:bg-red-800"
      >
        Try again
      </button>
    </div>
  );
}
