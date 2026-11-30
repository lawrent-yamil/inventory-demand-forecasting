"use client";

export default function Error({ reset }: { reset: () => void }) {
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 dark:border-red-900 dark:bg-red-950/40 p-6">
      <h2 className="font-medium text-red-800 dark:text-red-300">Something went wrong</h2>
      <p className="mt-1 text-sm text-red-700 dark:text-red-300">
        The API could not be reached. In the online demo the API runs on a free plan that sleeps
        when idle and takes up to a minute to wake up, so please try again shortly.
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
