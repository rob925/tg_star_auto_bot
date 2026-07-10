import { useEffect, useRef, useState } from "react";
import {
  checkPayment,
  createPayment,
  type Invoice,
  type Order,
} from "../api";
import { haptic, openTonLink } from "../telegram";

interface Props {
  order: Order;
  onClose: () => void;
  onDelivered: () => void;
}

type Method = "ton" | "card";

export default function PaymentSheet({ order, onClose, onDelivered }: Props) {
  const [method, setMethod] = useState<Method>("ton");
  const [invoice, setInvoice] = useState<Invoice | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState<string>(order.status);
  const pollRef = useRef<number | null>(null);

  async function pay(m: Method) {
    setMethod(m);
    setError("");
    setLoading(true);
    setInvoice(null);
    try {
      const inv = await createPayment(order.id, m);
      setInvoice(inv);
      if (m === "ton" && inv.ton_deeplink) {
        startPolling();
      }
      if (m === "card" && inv.payment_url) {
        openTonLink(inv.payment_url);
        startPolling();
      }
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }

  function startPolling() {
    stopPolling();
    pollRef.current = window.setInterval(async () => {
      try {
        const st = await checkPayment(order.id);
        setStatus(st.order_status);
        if (
          st.order_status === "paid" ||
          st.order_status === "delivering" ||
          st.order_status === "delivered"
        ) {
          haptic("success");
          stopPolling();
          onDelivered();
        }
      } catch {
        /* Keep polling while the payment status is unavailable. */
      }
    }, 5000);
  }

  function stopPolling() {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
  }

  useEffect(() => stopPolling, []);

  function copy(text: string) {
    navigator.clipboard?.writeText(text);
    haptic("light");
  }

  const waiting = invoice && status === "pending";

  return (
    <div className="sheet-backdrop" onClick={onClose}>
      <div className="sheet" onClick={(e) => e.stopPropagation()}>
        <div className="grabber" />
        <h3>Order payment #{order.id}</h3>

        <div className="row" style={{ marginBottom: 16 }}>
          <div
            className={`chip ${method === "ton" ? "active" : ""}`}
            onClick={() => pay("ton")}
          >
            ◆ Crypto (TON)
          </div>
          <div
            className={`chip ${method === "card" ? "active" : ""}`}
            onClick={() => pay("card")}
          >
            💳 Card / SBP
          </div>
        </div>

        {loading && <div className="spinner" />}

        {invoice && method === "ton" && (
          <div className="pay-box">
            <div className="pay-row">
              <span className="k">Total</span>
              <span className="v">{invoice.amount_ton} TON</span>
            </div>
            <div className="pay-row">
              <span className="k">Address</span>
              <span className="v">
                {invoice.pay_to}
                <br />
                <span className="copy" onClick={() => copy(invoice.pay_to || "")}>
                  copy
                </span>
              </span>
            </div>
            <div className="pay-row">
              <span className="k">Comment</span>
              <span className="v">
                {invoice.comment}
                <br />
                <span className="copy" onClick={() => copy(invoice.comment || "")}>
                  copy
                </span>
              </span>
            </div>
            <p className="muted" style={{ fontSize: 13 }}>
              Add the comment exactly as shown so we can match your payment.
              The invoice is active for {invoice.expires_in_minutes} minutes.
            </p>
            <button
              className="btn"
              onClick={() => invoice.ton_deeplink && openTonLink(invoice.ton_deeplink)}
            >
              Open in wallet
            </button>
            <div className="center muted" style={{ marginTop: 12 }}>
              Waiting for payment...
            </div>
          </div>
        )}

        {invoice && method === "card" && invoice.payment_url && (
          <div className="pay-box center">
            <p>Open the card payment page:</p>
            <button className="btn" onClick={() => openTonLink(invoice.payment_url!)}>
              Continue to payment
            </button>
          </div>
        )}

        {error && <div className="error">{error}</div>}
        {waiting && !error && (
          <p className="muted center" style={{ marginTop: 10, fontSize: 13 }}>
            The status will update automatically after payment.
          </p>
        )}

        <button className="btn ghost" style={{ marginTop: 14 }} onClick={onClose}>
          Close
        </button>
      </div>
    </div>
  );
}
