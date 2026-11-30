"use client";

import { useActionState, useState } from "react";

import { registerStockChange, type FormState } from "@/app/products/[id]/actions";

const help: Record<string, string> = {
  sale: "Units sold to a customer. Rejected if there is not enough stock.",
  purchase: "Units received from the supplier.",
  adjustment: "Correction after a count. Use a negative number to remove units.",
};

export function StockForm({ productId }: { productId: number }) {
  const [kind, setKind] = useState("sale");
  const [state, formAction, pending] = useActionState<FormState, FormData>(
    registerStockChange.bind(null, productId),
    null,
  );

  return (
    <form action={formAction} className="space-y-3">
      <div className="grid grid-cols-2 gap-3">
        <label className="text-sm">
          <span className="text-slate-600">Type</span>
          <select
            name="kind"
            value={kind}
            onChange={(e) => setKind(e.target.value)}
            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2"
          >
            <option value="sale">Sale</option>
            <option value="purchase">Purchase</option>
            <option value="adjustment">Adjustment</option>
          </select>
        </label>
        <label className="text-sm">
          <span className="text-slate-600">Quantity</span>
          <input
            name="quantity"
            type="number"
            step={1}
            min={kind === "adjustment" ? undefined : 1}
            required
            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2"
          />
        </label>
      </div>
      {kind !== "sale" && (
        <label className="block text-sm">
          <span className="text-slate-600">Note</span>
          <input
            name="note"
            maxLength={500}
            className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2"
          />
        </label>
      )}
      <p className="text-xs text-slate-500">{help[kind]}</p>
      <div className="flex items-center gap-3">
        <button
          disabled={pending}
          className="rounded-md bg-slate-900 px-4 py-2 text-sm text-white hover:bg-slate-700 disabled:opacity-50"
        >
          {pending ? "Saving..." : "Save"}
        </button>
        {state && (
          <p className={`text-sm ${state.ok ? "text-emerald-700" : "text-red-700"}`}>
            {state.message}
          </p>
        )}
      </div>
    </form>
  );
}
