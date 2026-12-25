/**
 * Serves one Vercel build made by build.mjs on a free loopback port: static files first, then the
 * server function, as Vercel does. Prints the port, then every requested address, as an access log.
 * usage: node tests/auth-form/serve.mjs FOLDER BUILD
 */
import { readFile } from "node:fs/promises";
import http from "node:http";
import path from "node:path";
import process from "node:process";
import { pathToFileURL } from "node:url";

const [folder, build] = process.argv.slice(2);
const output = path.resolve(folder, build);
const files = path.join(output, "static") + path.sep;
const TYPES = { ".js": "text/javascript", ".css": "text/css", ".svg": "image/svg+xml" };
Object.assign(process.env, JSON.parse(await readFile(path.join(folder, "deployment.json"))));
const entry = pathToFileURL(path.join(output, "functions/__server.func/index.mjs")).href;
const app = (await import(entry)).default;

async function answer(request, response) {
  console.log(`${request.method} ${request.url}`);
  const url = new URL(request.url, `http://${request.headers.host}`);
  const file = path.join(files, decodeURIComponent(url.pathname));
  const found =
    file.startsWith(files) && path.extname(file) && (await readFile(file).catch(() => null));
  if (found) {
    const type = TYPES[path.extname(file)] ?? "application/octet-stream";
    response.writeHead(200, { "content-type": type, "cache-control": "no-store" });
    return response.end(found);
  }
  const chunks = [];
  for await (const chunk of request) chunks.push(chunk);
  const { method, headers } = request;
  const body = ["GET", "HEAD"].includes(method) ? undefined : Buffer.concat(chunks);
  const reply = await app.fetch(new Request(url, { method, headers, body }), {});
  const said = Object.fromEntries(reply.headers);
  // One entry per name would keep only the last cookie.
  const cookies = reply.headers.getSetCookie();
  if (cookies.length) said["set-cookie"] = cookies;
  response.writeHead(reply.status, said);
  response.end(Buffer.from(await reply.arrayBuffer()));
}

const server = http.createServer((request, response) =>
  answer(request, response).catch((error) => {
    console.error(error);
    if (!response.headersSent) response.writeHead(500);
    response.end();
  }),
);
server.listen(0, "127.0.0.1", () => console.log(server.address().port));
