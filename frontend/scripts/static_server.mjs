// INTENTION: Zero-dependency static server for CRA build.
// Gzip compression for text assets. SPA fallback to index.html.
// Cache policy: hashed assets = 1y immutable, index.html = no-store.

import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import url from "node:url";
import zlib from "node:zlib";

function getArg(name, fallback) {
  const i = process.argv.indexOf(name);
  return i >= 0 && process.argv[i + 1] ? process.argv[i + 1] : fallback;
}

const PORT = Number(getArg("--port", process.env.PORT));
if (!Number.isInteger(PORT) || PORT < 1 || PORT > 65535) {
  throw new Error("An explicit valid PORT or --port is required");
}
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

// Extensions worth compressing (text-based)
const COMPRESSIBLE = new Set([".html", ".js", ".css", ".json", ".svg", ".map", ".txt"]);

function safeJoin(root, reqPath) {
  const decoded = decodeURIComponent(reqPath);
  const clean = decoded.split("?")[0].split("#")[0];
  const joined = path.normalize(path.join(root, clean));
  if (!joined.startsWith(root)) return null;
  return joined;
}

function isHashedAsset(p) {
  return /\/static\/.+\.[0-9a-f]{8,}\./i.test(p) || /\.[0-9a-f]{8,}\./i.test(p);
}

function send(res, status, headers, bodyStreamOrBuffer) {
  res.writeHead(status, headers);
  if (res.req.method === "HEAD") return res.end();
  if (bodyStreamOrBuffer?.pipe) return bodyStreamOrBuffer.pipe(res);
  res.end(bodyStreamOrBuffer);
}

function acceptsGzip(req) {
  const ae = req.headers["accept-encoding"] || "";
  return ae.includes("gzip");
}

// Hashed files never change: each is packed once (brotli when the browser takes it, else gzip) and kept in memory.
const packed = new Map();
function packedBody(filePath, enc) {
  const key = enc + ":" + filePath;
  if (!packed.has(key)) {
    if (packed.size > 1500) packed.clear();
    const raw = fs.readFileSync(filePath);
    packed.set(key, new Promise((resolve, reject) => {
      const done = (err, out) => (err ? reject(err) : resolve(out));
      if (enc === "br") {
        zlib.brotliCompress(raw, { params: { [zlib.constants.BROTLI_PARAM_QUALITY]: 11, [zlib.constants.BROTLI_PARAM_SIZE_HINT]: raw.length } }, done);
      } else {
        zlib.gzip(raw, { level: 9 }, done);
      }
    }).catch((err) => { packed.delete(key); throw err; }));
  }
  return packed.get(key);
}

function serveFile(req, res, filePath, urlPath) {
  const ext = path.extname(filePath).toLowerCase();
  const contentType = MIME[ext] || "application/octet-stream";
  const stat = fs.statSync(filePath);
  const shouldCompress = COMPRESSIBLE.has(ext) && stat.size > 1024 && acceptsGzip(req);
  const ae = req.headers["accept-encoding"] || "";
  const packOnce = COMPRESSIBLE.has(ext) && stat.size > 1024 && isHashedAsset(urlPath) && ext !== ".html";
  const enc = /\bbr\b/.test(ae) ? "br" : (acceptsGzip(req) ? "gzip" : "");

  const headers = {
    "Content-Type": contentType,
    "Vary": "Accept-Encoding",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Strict-Transport-Security": "max-age=31536000",
  };

  // Cache rules
  if (ext === ".html") {
    headers["Cache-Control"] = "no-store";
  } else if (isHashedAsset(urlPath)) {
    headers["Cache-Control"] = "public, max-age=31536000, immutable";
  } else {
    headers["Cache-Control"] = "public, max-age=300";
  }

  if (packOnce && enc) {
    return packedBody(filePath, enc).then((body) => {
      headers["Content-Encoding"] = enc;
      headers["Content-Length"] = String(body.length);
      send(res, 200, headers, body);
    }, () => send(res, 500, { "Cache-Control": "no-store" }, "Internal error"));
  }

  const stream = fs.createReadStream(filePath);
  stream.on("error", () => send(res, 500, { "Cache-Control": "no-store" }, "Internal error"));

  if (shouldCompress) {
    headers["Content-Encoding"] = "gzip";
    // No Content-Length with gzip (chunked transfer)
    res.writeHead(200, headers);
    if (req.method === "HEAD") return res.end();
    stream.pipe(zlib.createGzip({ level: 6 })).pipe(res);
  } else {
    headers["Content-Length"] = String(stat.size);
    send(res, 200, headers, stream);
  }
}

const server = http.createServer((req, res) => {
  try {
    const parsed = url.parse(req.url || "/");
    const reqPath = parsed.pathname || "/";
    const filePath = safeJoin(ROOT, reqPath);

    if (!filePath) return send(res, 400, { "Cache-Control": "no-store" }, "Bad request");

    // Direct file if exists
    if (fs.existsSync(filePath) && fs.statSync(filePath).isFile()) {
      return serveFile(req, res, filePath, reqPath);
    }

    // If directory, try index.html inside it
    if (fs.existsSync(filePath) && fs.statSync(filePath).isDirectory()) {
      const idx = path.join(filePath, "index.html");
      if (fs.existsSync(idx)) return serveFile(req, res, idx, reqPath);
    }

    // SPA fallback
    if (fs.existsSync(INDEX)) return serveFile(req, res, INDEX, "/index.html");

    return send(res, 404, { "Cache-Control": "no-store" }, "Not found");
  } catch (e) {
    return send(res, 500, { "Cache-Control": "no-store" }, "Internal error");
  }
});

server.listen(PORT, "0.0.0.0", () => {
  console.log(`[static_server] Serving ${ROOT} on :${PORT} (gzip enabled)`);
  // The files every first open needs are packed at start, so the first visitor does not wait for it.
  try {
    const manifest = JSON.parse(fs.readFileSync(path.join(ROOT, "asset-manifest.json"), "utf8"));
    for (const f of manifest.entrypoints || []) packedBody(path.join(ROOT, f), "br").catch(() => {});
  } catch (e) {}
});
