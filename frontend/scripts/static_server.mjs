// INTENTION: Zero-dependency static server for CRA build.
// Removes need for node_modules at runtime. SPA fallback to index.html.
// Cache policy: hashed assets = 1y immutable, index.html = no-store.

import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import url from "node:url";

function getArg(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

const PORT = Number(getArg("--port", process.env.PORT || "3000"));
const ROOT = path.resolve(getArg("--dir", "build"));
const INDEX = path.join(ROOT, "index.html");

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".svg": "image/svg+xml",
  ".ico": "image/x-icon",
  ".map": "application/json; charset=utf-8",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".ttf": "font/ttf",
  ".txt": "text/plain; charset=utf-8",
  ".webp": "image/webp",
  ".gif": "image/gif",
  ".mp4": "video/mp4",
  ".webm": "video/webm",
  ".pdf": "application/pdf",
};

function safeJoin(root, reqPath) {
  const decoded = decodeURIComponent(reqPath);
  const clean = decoded.split("?")[0].split("#")[0];
  const joined = path.normalize(path.join(root, clean));
  if (!joined.startsWith(root)) return null; // path traversal guard
  return joined;
}

function isHashedAsset(p) {
  // CRA hashed assets usually under /static + contain .[hash].
  return /\/static\/.+\.[0-9a-f]{8,}\./i.test(p) || /\.[0-9a-f]{8,}\./i.test(p);
}

function send(res, status, headers, bodyStreamOrBuffer) {
  res.writeHead(status, headers);
  if (res.req.method === "HEAD") return res.end();
  if (bodyStreamOrBuffer?.pipe) return bodyStreamOrBuffer.pipe(res);
  res.end(bodyStreamOrBuffer);
}

function serveFile(res, filePath, urlPath) {
  const ext = path.extname(filePath).toLowerCase();
  const contentType = MIME[ext] || "application/octet-stream";

  const stat = fs.statSync(filePath);

  const headers = {
    "Content-Type": contentType,
    "Content-Length": String(stat.size),
  };

  // Cache rules
  if (ext === ".html") {
    headers["Cache-Control"] = "no-store";
  } else if (isHashedAsset(urlPath)) {
    headers["Cache-Control"] = "public, max-age=31536000, immutable";
  } else {
    headers["Cache-Control"] = "public, max-age=300";
  }

  const stream = fs.createReadStream(filePath);
  stream.on("error", () => send(res, 500, { "Cache-Control": "no-store" }, "Internal error"));
  send(res, 200, headers, stream);
}

const server = http.createServer((req, res) => {
  try {
    const parsed = url.parse(req.url || "/");
    const reqPath = parsed.pathname || "/";
    const filePath = safeJoin(ROOT, reqPath);

    if (!filePath) return send(res, 400, { "Cache-Control": "no-store" }, "Bad request");

    // Direct file if exists
    if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
      return serveFile(res, filePath, reqPath);
    }

    // If directory, try index.html inside it
    if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
      const idx = path.join(filePath, "index.html");
      if (fs.existsSync(idx)) return serveFile(res, idx, reqPath);
    }

    // SPA fallback → main index.html
    if (fs.existsSync(INDEX)) return serveFile(res, INDEX, "/index.html");

    return send(res, 404, { "Cache-Control": "no-store" }, "Not found");
  } catch (e) {
    return send(res, 500, { "Cache-Control": "no-store" }, "Internal error");
  }
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`[static_server] Serving ${ROOT} on :${PORT}`);
});
