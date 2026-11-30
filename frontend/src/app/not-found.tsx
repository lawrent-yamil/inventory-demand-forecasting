import Link from "next/link";

export default function NotFound() {
  return (
    <div>
      <h1 className="text-xl font-semibold">Not found</h1>
      <Link href="/products" className="mt-2 inline-block text-sm text-accent hover:underline">
        Back to products
      </Link>
    </div>
  );
}
