import { useState } from "react";
import { makePayment } from "../services/paymentService";
import { getErrorMessage } from "../services/api";

// Shared payment logic for the purchase wizard and the "Pay now" pop-up.
// A declined card comes back with status "FAILED" — we show the reason and let the user retry.
export default function usePayment(onSuccess) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const pay = async (purchaseId, details) => {
    setBusy(true);
    setError("");
    try {
      // short pause so the "Processing..." state is visible, like a real gateway
      const [payment] = await Promise.all([
        makePayment({ purchase_id: purchaseId, ...details }),
        new Promise((resolve) => setTimeout(resolve, 900)),
      ]);
      if (payment.status === "FAILED") {
        setError(`Payment failed: ${payment.failure_reason}. Please try another card or method.`);
      } else {
        await onSuccess(payment);
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return { pay, busy, error };
}
