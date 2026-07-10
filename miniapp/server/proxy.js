const BACKEND_URL = process.env.BACKEND_URL || "http://localhost:8000";

function collectBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    req.on("data", (chunk) => chunks.push(chunk));
    req.on("end", () => resolve(Buffer.concat(chunks)));
    req.on("error", reject);
  });
}

export async function proxy(req, res, backendPath) {
  const target = `${BACKEND_URL.replace(/\/$/, "")}${backendPath}`;
  const headers = {
    "bypass-tunnel-reminder": "1",
  };
  if (req.headers["content-type"]) {
    headers["content-type"] = req.headers["content-type"];
  }

  const body = req.method === "GET" || req.method === "HEAD" ? undefined : await collectBody(req);
  const upstream = await fetch(target, {
    method: req.method,
    headers,
    body,
  });

  res.status(upstream.status);
  const contentType = upstream.headers.get("content-type");
  if (contentType) res.setHeader("content-type", contentType);
  res.send(Buffer.from(await upstream.arrayBuffer()));
}
