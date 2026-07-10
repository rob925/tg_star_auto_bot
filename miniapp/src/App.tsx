import { useEffect, useMemo, useState } from "react";
import {
  createOrder,
  getCatalog,
  getMyOrders,
  type Catalog,
  type CatalogItem,
  type Order,
} from "./api";
import { getUser, haptic } from "./telegram";
import PaymentSheet from "./components/PaymentSheet";

type Tab = "stars" | "premium" | "orders";

function StarGlyph({ compact = false }: { compact?: boolean }) {
  return (
    <span className={`star-glyph ${compact ? "compact" : ""}`} aria-hidden="true">
      <svg viewBox="0 0 32 32" focusable="false">
        <path d="M16 3.5l3.12 8.53 8.78.66-6.78 5.76 2.08 8.8L16 22.56 8.8 27.25l2.08-8.8-6.78-5.76 8.78-.66L16 3.5z" />
      </svg>
    </span>
  );
}

function DiamondGlyph({ compact = false }: { compact?: boolean }) {
  return (
    <span className={`diamond-glyph ${compact ? "compact" : ""}`} aria-hidden="true">
      <svg viewBox="0 0 32 32" focusable="false">
        <path d="M8.4 5.8h15.2l5 7.2L16 27 3.4 13l5-7.2z" />
        <path d="M8.4 5.8 16 27l7.6-21.2M3.4 13h25.2M11.3 13 16 5.8l4.7 7.2" />
      </svg>
    </span>
  );
}

function ProductMark({ type, compact = false }: { type: Tab; compact?: boolean }) {
  if (type === "stars") {
    return <StarGlyph compact={compact} />;
  }

  if (type === "premium") {
    return <DiamondGlyph compact={compact} />;
  }

  return (
    <span className={`product-emoji ${compact ? "compact" : ""}`} aria-hidden="true">
      📦
    </span>
  );
}

const STATUS_LABELS: Record<string, string> = {
  pending: "Awaiting payment",
  paid: "Paid",
  delivering: "Delivering",
  delivered: "Delivered",
  failed: "Failed",
  expired: "Expired",
  refunded: "Refunded",
};

export default function App() {
  const [tab, setTab] = useState<Tab>("stars");
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [selected, setSelected] = useState<CatalogItem | null>(null);
  const [recipient, setRecipient] = useState("");
  const [toSelf, setToSelf] = useState(true);
  const [error, setError] = useState("");
  const [creating, setCreating] = useState(false);
  const [payOrder, setPayOrder] = useState<Order | null>(null);
  const [orders, setOrders] = useState<Order[]>([]);
  const [loadingCatalog, setLoadingCatalog] = useState(true);

  const user = getUser();

  useEffect(() => {
    getCatalog()
      .then((data) => {
        setCatalog(data);
        setError("");
      })
      .catch((e) => setError((e as Error).message))
      .finally(() => setLoadingCatalog(false));
  }, []);

  async function reloadCatalog() {
    setLoadingCatalog(true);
    setError("");
    try {
      const data = await getCatalog();
      setCatalog(data);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoadingCatalog(false);
    }
  }

  useEffect(() => {
    if (toSelf && user?.username) {
      setRecipient(user.username);
    }
  }, [toSelf, user]);

  useEffect(() => {
    if (tab === "orders") {
      getMyOrders().then(setOrders).catch(() => setOrders([]));
    }
  }, [tab, payOrder]);

  const items = useMemo(() => {
    if (!catalog) return [];
    return tab === "premium" ? catalog.premium : catalog.stars;
  }, [catalog, tab]);

  function pick(item: CatalogItem) {
    haptic("light");
    setSelected(item);
  }

  async function checkout() {
    if (!selected) return;
    const name = recipient.trim().replace(/^@/, "");
    if (!name) {
      setError("Enter the recipient @username");
      return;
    }
    setError("");
    setCreating(true);
    try {
      const order = await createOrder(selected.product_type, selected.quantity, name);
      haptic("success");
      setPayOrder(order);
      setSelected(null);
    } catch (e) {
      haptic("error");
      setError((e as Error).message);
    } finally {
      setCreating(false);
    }
  }

  return (
    <div className="app">
      <div className="header">
        <div className="brand">
          <div className="logo">✦</div>
          <div>StarShop</div>
        </div>
        <div className="balance-pill">
          {user ? `@${user.username || user.first_name}` : "Guest"}
        </div>
      </div>

      <div className="tabs">
        {(["stars", "premium", "orders"] as Tab[]).map((t) => (
          <div
            key={t}
            className={`tab ${tab === t ? "active" : ""}`}
            onClick={() => {
              haptic("light");
              setTab(t);
            }}
          >
            {t === "stars" ? "★ Stars" : t === "premium" ? "◆ Premium" : "📦 Orders"}
          </div>
        ))}
      </div>

      {tab !== "orders" && (
        <div className="hero">
          <h1>{tab === "stars" ? "Telegram Stars" : "Telegram Premium"}</h1>
          <p>
            {tab === "stars"
              ? "Stars for gifts, reactions, and content. Delivered to any @username in minutes."
              : "Premium for yourself or as a gift. Activated automatically after payment."}
          </p>
        </div>
      )}

      {tab !== "orders" && error && !selected && (
        <div className="error-box">
          <div>Catalog failed to load: {error}</div>
          <button className="btn secondary compact" onClick={reloadCatalog}>
            Retry
          </button>
        </div>
      )}

      {tab === "orders" ? (
        <OrdersView orders={orders} onPay={setPayOrder} />
      ) : loadingCatalog ? (
        <div className="spinner" />
      ) : items.length === 0 ? (
        <div className="empty">
          Catalog is empty.
          <br />
          Try refreshing the app.
        </div>
      ) : (
        <div className="grid">
          {items.map((it) => (
            <div
              key={`${it.product_type}-${it.quantity}`}
              className={`card ${
                selected?.quantity === it.quantity &&
                selected?.product_type === it.product_type
                  ? "selected"
                  : ""
              }`}
              onClick={() => pick(it)}
            >
              <div className="qty">
                <ProductMark type={tab} /> {it.quantity}
                {tab === "premium" ? " mo" : ""}
              </div>
              <div className="sub">{tab === "stars" ? "Stars" : "Premium"}</div>
              <div className="price">
                {it.price_display.toLocaleString("ru-RU")} {it.display_currency}
                <small>≈ {it.price_ton.toFixed(2)} TON</small>
              </div>
            </div>
          ))}
        </div>
      )}

      {selected && (
        <div className="sheet-backdrop" onClick={() => setSelected(null)}>
          <div className="sheet" onClick={(e) => e.stopPropagation()}>
            <div className="grabber" />
            <h3>
              {selected.product_type === "stars"
                ? (
                    <>
                      <StarGlyph compact /> {selected.quantity} Stars
                    </>
                  )
                : (
                    <>
                      <DiamondGlyph compact /> Premium {selected.quantity} mo
                    </>
                  )}
            </h3>

            <div className="field">
              <div className="row">
                <div
                  className={`chip ${toSelf ? "active" : ""}`}
                  onClick={() => setToSelf(true)}
                >
                  For me
                </div>
                <div
                  className={`chip ${!toSelf ? "active" : ""}`}
                  onClick={() => setToSelf(false)}
                >
                  As a gift
                </div>
              </div>
            </div>

            <div className="field">
              <label>Recipient @username</label>
              <input
                className="input"
                placeholder="username"
                value={recipient}
                onChange={(e) => {
                  setToSelf(false);
                  setRecipient(e.target.value);
                }}
              />
            </div>

            <div className="pay-row" style={{ marginTop: 16 }}>
              <span className="k">Total</span>
              <span className="v">
                {selected.price_display.toLocaleString("ru-RU")}{" "}
                {selected.display_currency} · ≈ {selected.price_ton.toFixed(2)} TON
              </span>
            </div>

            {error && <div className="error">{error}</div>}

            <button
              className="btn"
              style={{ marginTop: 16 }}
              disabled={creating}
              onClick={checkout}
            >
              {creating ? "Creating order..." : "Continue to payment"}
            </button>
          </div>
        </div>
      )}

      {payOrder && (
        <PaymentSheet
          order={payOrder}
          onClose={() => setPayOrder(null)}
          onDelivered={() => {
            setTab("orders");
          }}
        />
      )}
    </div>
  );
}

function OrdersView({
  orders,
  onPay,
}: {
  orders: Order[];
  onPay: (o: Order) => void;
}) {
  if (orders.length === 0) {
    return (
      <div className="empty">
        You do not have any orders yet.
        <br />
        Choose an item in the Stars or Premium tab.
      </div>
    );
  }
  return (
    <div>
      {orders.map((o) => (
        <div className="order" key={o.id}>
          <div className="top">
            <span>
              {o.product_type === "stars"
                ? (
                    <>
                      <StarGlyph compact /> {o.quantity} Stars
                    </>
                  )
                : (
                    <>
                      <DiamondGlyph compact /> Premium {o.quantity} mo
                    </>
                  )}
            </span>
            <span className={`status ${o.status}`}>
              {STATUS_LABELS[o.status] || o.status}
            </span>
          </div>
          <div className="muted" style={{ marginTop: 4, fontSize: 13 }}>
            #{o.id} → @{o.recipient_username} ·{" "}
            {o.price_display.toLocaleString("ru-RU")} {o.display_currency}
          </div>
          {o.status === "pending" && (
            <button
              className="btn secondary"
              style={{ marginTop: 10 }}
              onClick={() => onPay(o)}
            >
              Pay
            </button>
          )}
        </div>
      ))}
    </div>
  );
}
