/**
 * Serves the Vercel builds made by build.mjs on one loopback port: static files first, then the
 * server function, as Vercel does. The cookie "build" says which build answers; default: main.
 * Each build runs in its own thread: the bundles keep their state in globalThis, and in one thread
 * they give each other's file names to the page.
 * usage: node tests/first-login/serve.mjs FOLDER PORT
 */
import { readFile } from "node:fs/promises";
import http from "node:http";
import path from "node:path";
import process from "node:process";
import { fileURLToPath, pathToFileURL } from "node:url";
import { isMainThread, parentPort, Worker, workerData } from "node:worker_threads";

const TYPES = {
  ".js": "text/javascript",
  ".css": "text/css",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".json": "application/json",
  ".webmanifest": "application/manifest+json",
  ".woff2": "font/woff2",
};

/** One build: requests come in and answers go out as messages. */
async function runBuild(output) {
  const entry = pathToFileURL(path.join(output, "functions/__server.func/index.mjs")).href;
  const server = (await import(entry)).default;
  parentPort.on("message", async ({ id, url, ...init }) => {
    try {
      const reply = await server.fetch(new Request(url, init), {});
      const body = Buffer.from(await reply.arrayBuffer());
      parentPort.postMessage({ id, status: reply.status, headers: [...reply.headers], body });
    } catch (error) {
      parentPort.postMessage({ id, status: 500, headers: [], body: String(error) });
    }
  });
}

const builds = new Map();
let last = 0;
function ask(output, message) {
  if (!builds.has(output)) {
    const waiting = new Map();
    const worker = new Worker(fileURLToPath(import.meta.url), { workerData: output });
    worker.on("message", (reply) => {
      waiting.get(reply.id)(reply);
      waiting.delete(reply.id);
    });
    builds.set(output, { worker, waiting });
  }
  const { worker, waiting } = builds.get(output);
  return new Promise((resolve) => {
    const id = ++last;
    waiting.set(id, resolve);
    worker.postMessage({ id, ...message });
  });
}

async function answer(folder, port, request, response) {
  const url = new URL(request.url, `http://127.0.0.1:${port}`);
  const build = /(?:^|; )build=([a-z_]+)/.exec(request.headers.cookie ?? "")?.[1] ?? "main";
  const output = path.resolve(folder, build);
  const file = path.join(output, "static", decodeURIComponent(url.pathname));
  if (file.startsWith(path.join(output, "static") + path.sep) && path.extname(file)) {
    const body = await readFile(file).catch(() => null);
    if (body) {
      const type = TYPES[path.extname(file)] ?? "application/octet-stream";
      response.writeHead(200, { "content-type": type, "cache-control": "no-store" });
      return response.end(body);
    }
  }
  const chunks = [];
  for await (const chunk of request) chunks.push(chunk);
  const reply = await ask(output, {
    url: url.href,
    method: request.method,
    headers: request.headers,
    body: ["GET", "HEAD"].includes(request.method) ? undefined : Buffer.concat(chunks),
  });
  response.writeHead(reply.status, Object.fromEntries(reply.headers));
  response.end(reply.body);
}

if (isMainThread) {
  const [folder, port] = process.argv.slice(2);
  const deployment = await readFile(path.join(folder, "deployment.json"), "utf8");
  Object.assign(process.env, JSON.parse(deployment)); // the threads get a copy
  http
    .createServer((request, response) =>
      answer(folder, port, request, response).catch((error) => {
        console.error(error);
        if (!response.headersSent) response.writeHead(500);
        response.end();
      }),
    )
    .listen(Number(port), "127.0.0.1", () => console.log("ready"));
} else {
  await runBuild(workerData);
}
