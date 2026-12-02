// Generates downloadable PDF documents in the browser with jsPDF:
// a policy certificate and a payment receipt.
import { jsPDF } from "jspdf";
import { formatDate, formatDateTime, durationLabel } from "./format";

const DARK = [38, 34, 31];
const BRASS = [168, 137, 90];
const MUTED = [107, 100, 92];
// jsPDF's built-in fonts cannot draw the ₹ sign, so PDFs use "Rs."
const money = (value) => `Rs. ${Number(value || 0).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;

function header(doc, title, subtitle) {
  doc.setFillColor(...DARK);
  doc.rect(0, 0, 210, 38, "F");
  doc.setFillColor(...BRASS);
  doc.rect(0, 38, 210, 1.5, "F");
  doc.setTextColor(255, 255, 255);
  doc.setFont("times", "bold");
  doc.setFontSize(20);
  doc.text("SecureLife Insurance", 16, 18);
  doc.setFont("helvetica", "normal");
  doc.setFontSize(10);
  doc.setTextColor(217, 194, 154);
  doc.text(subtitle, 16, 27);
  doc.setTextColor(...DARK);
  doc.setFont("times", "bold");
  doc.setFontSize(17);
  doc.text(title, 16, 56);
}

function rows(doc, startY, items) {
  let y = startY;
  items.forEach(([label, value]) => {
    doc.setFont("helvetica", "normal");
    doc.setFontSize(10);
    doc.setTextColor(...MUTED);
    doc.text(label, 16, y);
    doc.setFont("helvetica", "bold");
    doc.setTextColor(...DARK);
    doc.text(String(value ?? "—"), 80, y);
    doc.setDrawColor(230, 224, 214);
    doc.line(16, y + 3, 194, y + 3);
    y += 10;
  });
  return y;
}

function footer(doc, note) {
  doc.setFont("helvetica", "italic");
  doc.setFontSize(8.5);
  doc.setTextColor(...MUTED);
  doc.text(note, 16, 282);
  doc.text(`Generated on ${new Date().toLocaleString("en-IN")} · This is a computer-generated document (demo).`, 16, 288);
}

export function downloadPolicyCertificate(purchase, holder) {
  const doc = new jsPDF();
  header(doc, "Certificate of Insurance", `Policy No. ${purchase.policy_number}`);
  const end = rows(doc, 72, [
    ["Policy holder", holder?.full_name],
    ["Email", holder?.email],
    ["Plan", purchase.policy_name],
    ["Category", purchase.category],
    ["Sum insured", money(purchase.coverage_amount)],
    ["Premium paid (incl. GST)", money(purchase.premium)],
    ["Policy period", `${formatDate(purchase.start_date)} to ${formatDate(purchase.end_date)}`],
    ["Term", durationLabel(purchase.duration_months)],
    ["Insured age", purchase.insured_age],
    ["Members covered", purchase.members],
    ["Nominee", `${purchase.nominee_name} (${purchase.nominee_relation})`],
    ["Status", purchase.status],
  ]);
  doc.setFillColor(241, 233, 219);
  doc.roundedRect(16, end + 6, 178, 26, 3, 3, "F");
  doc.setFont("helvetica", "normal");
  doc.setFontSize(9.5);
  doc.setTextColor(...DARK);
  doc.text(
    doc.splitTextToSize(
      "This certifies that the above person is insured under the plan named, subject to the terms, conditions and exclusions of the policy wording.",
      168
    ),
    21,
    end + 15
  );
  footer(doc, "SecureLife Insurance — demo application. Not a real insurance contract.");
  doc.save(`${purchase.policy_number}-certificate.pdf`);
}

export function downloadReceipt(payment, payer) {
  const doc = new jsPDF();
  header(doc, "Payment Receipt", `Transaction ${payment.transaction_id}`);
  rows(doc, 72, [
    ["Received from", payer?.full_name || payment.client_name],
    ["Policy", payment.policy_name],
    ["Policy number", payment.policy_number],
    ["Amount", money(payment.amount)],
    ["Payment method", payment.method_detail || payment.method],
    ["Date & time", formatDateTime(payment.created_at)],
    ["Transaction ID", payment.transaction_id],
    ["Status", payment.status],
  ]);
  footer(doc, "Payments in this demo are simulated. No money was charged.");
  doc.save(`receipt-${payment.transaction_id}.pdf`);
}
