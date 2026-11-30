"use server";

import { revalidatePath } from "next/cache";

import { ApiError, apiPost } from "@/lib/api";

export type FormState = { ok: boolean; message: string } | null;

// Server Action: runs on the Next.js server when the form is submitted.
export async function registerStockChange(
  productId: number,
  _previous: FormState,
  formData: FormData,
): Promise<FormState> {
  const kind = String(formData.get("kind"));
  const quantity = Number(formData.get("quantity"));
  const note = String(formData.get("note") ?? "").trim() || null;

  if (!Number.isInteger(quantity) || quantity === 0) {
    return { ok: false, message: "Quantity must be a whole number other than zero." };
  }

  try {
    if (kind === "sale") {
      await apiPost("/sales", { product_id: productId, quantity });
    } else {
      await apiPost("/movements", {
        product_id: productId,
        movement_type: kind,
        quantity,
        note,
      });
    }
  } catch (error) {
    if (error instanceof ApiError) return { ok: false, message: error.message };
    throw error;
  }

  // Refresh the server-rendered data of the pages that show stock.
  revalidatePath(`/products/${productId}`);
  revalidatePath("/");
  return { ok: true, message: "Saved." };
}
