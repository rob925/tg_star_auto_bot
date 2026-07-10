// Telegram WebApp SDK wrapper.
import WebApp from "@twa-dev/sdk";

export function initTelegram() {
  try {
    WebApp.ready();
    WebApp.expand();
    WebApp.setHeaderColor("#0f1115");
    WebApp.setBackgroundColor("#0f1115");
  } catch {
    // Outside Telegram, for local browser development.
  }
}

// initData is used to authorize backend requests.
export function getInitData(): string {
  return WebApp.initData || "";
}

export function getUser() {
  return WebApp.initDataUnsafe?.user;
}

export function haptic(type: "light" | "medium" | "success" | "error" = "light") {
  try {
    if (type === "success" || type === "error") {
      WebApp.HapticFeedback.notificationOccurred(type);
    } else {
      WebApp.HapticFeedback.impactOccurred(type);
    }
  } catch {
    /* no-op outside Telegram */
  }
}

export function openLink(url: string) {
  try {
    WebApp.openLink(url);
  } catch {
    window.open(url, "_blank");
  }
}

// Open a ton:// wallet deeplink.
export function openTonLink(deeplink: string) {
  try {
    WebApp.openLink(deeplink);
  } catch {
    window.location.href = deeplink;
  }
}

export { WebApp };
