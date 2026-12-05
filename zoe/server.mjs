import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { questions, voiceSample } from "./questions.js";
import "./local-env.mjs";

const apiKey = process.env.ELEVENLABS_API_KEY?.trim();
const voiceId = process.env.ELEVENLABS_VOICE_ID?.trim() || "hpp4J3VqNfWAUOO0d1Us";
const port = Number(process.env.PORT || 8000);
const prompts = [voiceSample, ...questions];
const cache = new Map();
const assets = new Map([
  ["/", ["index.html", "text/html"]],
  ["/index.html", ["index.html", "text/html"]],
  ["/styles.css", ["styles.css", "text/css"]],
  ["/interview.js", ["interview.js", "text/javascript"]],
  ["/questions.js", ["questions.js", "text/javascript"]],
]);

function json(response, status, body) {
  response.writeHead(status, { "Content-Type": "application/json", "Cache-Control": "no-store" });
  response.end(JSON.stringify(body));
}

async function generate(text) {
  const url = `https://api.elevenlabs.io/v1/text-to-speech/${encodeURIComponent(voiceId)}/with-timestamps?output_format=mp3_44100_128`;
  const response = await fetch(url, {
    method: "POST",
    headers: { "xi-api-key": apiKey, "Content-Type": "application/json" },
    body: JSON.stringify({ text, model_id: "eleven_multilingual_v2" }),
    signal: AbortSignal.timeout(12000),
  });
  if (!response.ok) {
    console.warn(`ElevenLabs speech request failed (HTTP ${response.status}).`);
    throw new Error("ElevenLabs speech unavailable");
  }
  const { audio_base64, alignment } = await response.json();
  if (typeof audio_base64 !== "string" || !audio_base64) throw new Error("Audio missing");
  return { audio_base64, alignment };
}

const server = createServer(async (request, response) => {
  try {
    const { pathname, searchParams } = new URL(request.url, "http://127.0.0.1");
    // A different website should not be able to spend this local server's credits.
    if (request.headers.host !== `127.0.0.1:${port}` && request.headers.host !== `localhost:${port}`) {
      return json(response, 403, { error: "Use the local app address." });
    }
    if (pathname === "/api/voice" && request.method === "GET") {
      return json(response, 200, { enabled: Boolean(apiKey) });
    }
    if (pathname === "/api/speech" && request.method === "POST") {
      if (request.headers["sec-fetch-site"] === "cross-site" || request.headers["x-fieldwork-voice"] !== "1") {
        return json(response, 403, { error: "Use the app to request speech." });
      }
      if (!apiKey) return json(response, 503, { error: "ElevenLabs is unconfigured." });
      const index = searchParams.get("prompt");
      const text = index !== null && /^(0|[1-9]\d*)$/.test(index) ? prompts[Number(index)] : null;
      if (typeof text !== "string" || !text.trim() || text.length > 10000) {
        return json(response, 400, { error: "Unknown or invalid interview prompt." });
      }
      if (!cache.has(text)) {
        cache.set(text, generate(text).catch((error) => {
          cache.delete(text);
          throw error;
        }));
      }
      return json(response, 200, await cache.get(text));
    }
    const asset = request.method === "GET" && assets.get(pathname);
    if (!asset) return json(response, 404, { error: "Not found." });
    const [filename, type] = asset;
    const content = await readFile(new URL(filename, import.meta.url));
    response.writeHead(200, { "Content-Type": `${type}; charset=utf-8`, "Cache-Control": "no-cache" });
    response.end(content);
  } catch {
    json(response, 502, { error: "Voice or local app unavailable." });
  }
});

server.listen(port, "127.0.0.1", () => {
  console.log(`Fieldwork at http://127.0.0.1:${port} (ElevenLabs ${apiKey ? "enabled" : "unconfigured"})`);
});
