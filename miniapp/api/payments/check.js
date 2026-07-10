import { proxy } from "../../server/proxy.js";

export default function handler(req, res) {
  return proxy(req, res, "/api/payments/check");
}
