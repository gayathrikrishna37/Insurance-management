import Modal from "../components/Modal";
import PaymentForm from "./PaymentForm";
import usePayment from "./usePayment";
import useToast from "../hooks/useToast";
import { formatCurrency } from "../utils/format";

// Pop-up used to pay for a pending purchase or a renewal
export default function PayModal({ purchase, onClose, onPaid }) {
  const toast = useToast();
  const { pay, busy, error } = usePayment(async (payment) => {
    toast.success(`Payment successful · ${payment.transaction_id}`);
    onPaid(payment);
  });

  return (
    <Modal title="Complete payment" onClose={busy ? () => {} : onClose}>
      <div className="pay-summary">
        <div>
          <strong>{purchase.policy_name}</strong>
          <small className="muted">{purchase.policy_number}</small>
        </div>
        <strong className="pay-amount">{formatCurrency(purchase.premium)}</strong>
      </div>
      <PaymentForm amount={purchase.premium} busy={busy} error={error} onPay={(details) => pay(purchase.id, details)} />
    </Modal>
  );
}
