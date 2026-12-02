import { useState } from "react";
import Icon from "../components/Icon";
import Alert from "../components/Alert";
import FormField from "../components/FormField";
import { formatCurrency } from "../utils/format";

const BANKS = ["State Bank of India", "HDFC Bank", "ICICI Bank", "Axis Bank", "Kotak Mahindra Bank", "Canara Bank"];
const METHODS = [
  { id: "CARD", label: "Card", icon: "wallet" },
  { id: "UPI", label: "UPI", icon: "phone" },
  { id: "NETBANKING", label: "Net banking", icon: "landmark" },
];

const groupCard = (digits) => digits.replace(/(\d{4})(?=\d)/g, "$1 ");

function expiryProblem(expiry) {
  const match = /^(\d{2})\/(\d{2})$/.exec(expiry);
  if (!match) return "Enter expiry as MM/YY";
  const month = Number(match[1]);
  const year = 2000 + Number(match[2]);
  if (month < 1 || month > 12) return "Invalid expiry month";
  const endOfMonth = new Date(year, month, 0, 23, 59);
  return endOfMonth < new Date() ? "This card has expired" : "";
}

/*
  Realistic-looking (simulated) payment form. Only the last 4 card digits are sent to the
  server — the full number, expiry and CVV never leave the browser.
  onPay(details) must return a Promise; `error` is shown above the button.
*/
export default function PaymentForm({ amount, onPay, busy, error }) {
  const [method, setMethod] = useState("CARD");
  const [card, setCard] = useState({ number: "", name: "", expiry: "", cvv: "" });
  const [upiId, setUpiId] = useState("");
  const [bank, setBank] = useState(BANKS[0]);
  const [formError, setFormError] = useState("");

  const digits = card.number.replace(/\D/g, "");

  const handleCardChange = (e) => {
    const { name, value } = e.target;
    if (name === "number") return setCard({ ...card, number: groupCard(value.replace(/\D/g, "").slice(0, 16)) });
    if (name === "expiry") {
      const raw = value.replace(/\D/g, "").slice(0, 4);
      return setCard({ ...card, expiry: raw.length > 2 ? `${raw.slice(0, 2)}/${raw.slice(2)}` : raw });
    }
    if (name === "cvv") return setCard({ ...card, cvv: value.replace(/\D/g, "").slice(0, 3) });
    return setCard({ ...card, [name]: value });
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    let problem = "";
    if (method === "CARD") {
      if (digits.length !== 16) problem = "Card number must have 16 digits";
      else if (!card.name.trim()) problem = "Enter the name on the card";
      else problem = expiryProblem(card.expiry) || (card.cvv.length !== 3 ? "CVV must be 3 digits" : "");
    }
    if (method === "UPI" && !/^[\w.-]{2,}@[A-Za-z]{2,}$/.test(upiId)) problem = "Enter a valid UPI ID, e.g. name@okbank";
    setFormError(problem);
    if (problem) return;
    const details = { method };
    if (method === "CARD") details.card_last4 = digits.slice(-4);
    if (method === "UPI") details.upi_id = upiId;
    if (method === "NETBANKING") details.bank = bank;
    onPay(details);
  };

  return (
    <form className="payment-form" onSubmit={handleSubmit}>
      <div className="method-tabs" role="tablist">
        {METHODS.map((m) => (
          <button key={m.id} type="button" role="tab" aria-selected={method === m.id}
            className={`method-tab ${method === m.id ? "active" : ""}`} onClick={() => setMethod(m.id)}>
            <Icon name={m.icon} size={18} /> {m.label}
          </button>
        ))}
      </div>

      {method === "CARD" && (
        <>
          <div className="card-preview" aria-hidden="true">
            <div className="card-chip" />
            <div className="card-number">{card.number || "•••• •••• •••• ••••"}</div>
            <div className="card-meta">
              <span>{card.name.toUpperCase() || "CARD HOLDER"}</span>
              <span>{card.expiry || "MM/YY"}</span>
            </div>
          </div>
          <FormField label="Card number" id="card-number" name="number" inputMode="numeric" autoComplete="cc-number"
            placeholder="1234 5678 9012 3456" value={card.number} onChange={handleCardChange} />
          <FormField label="Name on card" id="card-name" name="name" autoComplete="cc-name" value={card.name} onChange={handleCardChange} />
          <div className="grid-2">
            <FormField label="Expiry" id="card-expiry" name="expiry" placeholder="MM/YY" inputMode="numeric"
              autoComplete="cc-exp" value={card.expiry} onChange={handleCardChange} />
            <FormField label="CVV" id="card-cvv" name="cvv" type="password" inputMode="numeric" autoComplete="cc-csc"
              value={card.cvv} onChange={handleCardChange} />
          </div>
          <p className="hint"><Icon name="alert" size={14} /> Demo: any 16-digit number works. A card ending in <strong>0002</strong> is declined.</p>
        </>
      )}

      {method === "UPI" && (
        <>
          <FormField label="UPI ID" id="upi-id" placeholder="yourname@okbank" value={upiId} onChange={(e) => setUpiId(e.target.value.trim())} />
          <p className="hint"><Icon name="phone" size={14} /> In a real app you would approve the request in your UPI app.</p>
        </>
      )}

      {method === "NETBANKING" && (
        <FormField label="Choose your bank" id="bank" as="select" value={bank} onChange={(e) => setBank(e.target.value)}>
          {BANKS.map((b) => <option key={b} value={b}>{b}</option>)}
        </FormField>
      )}

      <Alert>{formError || error}</Alert>
      <button type="submit" className="btn btn-primary btn-block btn-lg" disabled={busy}>
        {busy ? <><span className="spinner" /> Processing payment...</> : <><Icon name="lock" size={16} /> Pay {formatCurrency(amount)}</>}
      </button>
      <p className="secure-note"><Icon name="shield" size={14} /> Simulated payment — no real money is charged.</p>
    </form>
  );
}
