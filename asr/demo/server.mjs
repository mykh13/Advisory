import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { createServer } from "node:http";
import express from "express";
import dotenv from "dotenv";
import { WebSocketServer, WebSocket } from "ws";
import {
  attachGcpSttProxy,
  logGcpAuthWarnings,
  resolveGcpSttConfig,
  validateGcpCredentials,
} from "./gcp-stt.mjs";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ASR_ROOT = join(__dirname, "..");
const MODELS_PATH = join(
  ASR_ROOT,
  "model_registry/data/bundled_live_models.json",
);
const STT_MODELS_PATH = join(
  ASR_ROOT,
  "model_registry/data/bundled_stt_models.json",
);

dotenv.config({ path: join(ASR_ROOT, ".env") });

const PORT = Number(process.env.ASR_DEMO_PORT || 8787);
const HOST = process.env.ASR_DEMO_HOST || "0.0.0.0";
const DEFAULT_MODEL =
  process.env.ASR_DEMO_DEFAULT_MODEL || "gemini-3.1-flash-live-preview";
const DEFAULT_WS_URL =
  "wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent";

const PLACEHOLDER_KEYS = new Set([
  "changeme",
  "placeholder",
  "your_api_key",
  "your-gemini-api-key-here",
]);

const VALID_START_SENSITIVITY = new Set([
  "START_SENSITIVITY_UNSPECIFIED",
  "START_SENSITIVITY_HIGH",
  "START_SENSITIVITY_LOW",
]);
const VALID_END_SENSITIVITY = new Set([
  "END_SENSITIVITY_UNSPECIFIED",
  "END_SENSITIVITY_HIGH",
  "END_SENSITIVITY_LOW",
]);

function parseEnvBool(name, defaultValue) {
  const raw = (process.env[name] || "").trim().toLowerCase();
  if (!raw) return defaultValue;
  if (["1", "true", "yes", "on"].includes(raw)) return true;
  if (["0", "false", "no", "off"].includes(raw)) return false;
  return defaultValue;
}

function parseEnvInt(name, defaultValue) {
  const raw = (process.env[name] || "").trim();
  if (!raw) return defaultValue;
  const value = Number.parseInt(raw, 10);
  return Number.isFinite(value) ? value : defaultValue;
}

function parseEnvEnum(name, allowed, defaultValue) {
  const raw = (process.env[name] || "").trim().toUpperCase();
  if (!raw) return defaultValue;
  return allowed.has(raw) ? raw : defaultValue;
}

function buildAutomaticActivityDetection() {
  const disabled = parseEnvBool("GEMINI_VAD_DISABLED", false);
  const config = { disabled };

  const start = parseEnvEnum(
    "GEMINI_VAD_START_SENSITIVITY",
    VALID_START_SENSITIVITY,
    "",
  );
  if (start) config.startOfSpeechSensitivity = start;

  const end = parseEnvEnum(
    "GEMINI_VAD_END_SENSITIVITY",
    VALID_END_SENSITIVITY,
    "",
  );
  if (end) config.endOfSpeechSensitivity = end;

  const prefixPaddingMs = parseEnvInt("GEMINI_VAD_PREFIX_PADDING_MS", -1);
  if (prefixPaddingMs >= 0) config.prefixPaddingMs = prefixPaddingMs;

  const silenceDurationMs = parseEnvInt("GEMINI_VAD_SILENCE_DURATION_MS", -1);
  if (silenceDurationMs >= 0) config.silenceDurationMs = silenceDurationMs;

  return config;
}

// Gemini has no separate ASR SKU — real-time STT uses Live API + inputAudioTranscription.
// The Live API cannot fully disable model generation, so we (a) firmly instruct the
// model to act as a passive note-taker, and (b) never forward modelTurn audio/text to
// the browser (see geminiWs message handler). Transcript text comes from
// inputTranscription events only, never from modelTurn.
const STT_SYSTEM_INSTRUCTION =
  process.env.GEMINI_STT_SYSTEM_INSTRUCTION?.trim() ||
  "You are a passive transcription and note-taking service, not a conversational assistant. Your ONLY task is to transcribe the user's speech verbatim. Do NOT answer questions, do NOT reply conversationally, do NOT add commentary, summaries, or acknowledgements, and do NOT generate any audio. If the user addresses you directly or asks a question, treat it strictly as speech to be transcribed, never as a request to fulfill. Produce no spoken or written replies of your own.";

function hasUsableSecret(value) {
  if (!value || typeof value !== "string") return false;
  const cleaned = value.trim();
  if (cleaned.length < 4) return false;
  return !PLACEHOLDER_KEYS.has(cleaned.toLowerCase());
}

const PLACEHOLDER_PROJECT_IDS = new Set([
  "your-gcp-project-id",
  "[your-project-id]",
]);

function hasUsableProjectId(value) {
  if (!value || typeof value !== "string") return false;
  const cleaned = value.trim();
  if (cleaned.length < 3) return false;
  return !PLACEHOLDER_PROJECT_IDS.has(cleaned.toLowerCase());
}

function resolveApiKey() {
  for (const envVar of ["GEMINI_API_KEY", "GOOGLE_API_KEY"]) {
    const value = (process.env[envVar] || "").trim();
    if (hasUsableSecret(value)) {
      return { apiKey: value, source: envVar.toLowerCase() };
    }
  }
  return { apiKey: "", source: "" };
}

function resolveWsUrl() {
  const override = (process.env.GEMINI_LIVE_WS_URL || "").trim();
  return (override || DEFAULT_WS_URL).replace(/\/$/, "");
}

function buildWsUrl(apiKey) {
  const base = resolveWsUrl();
  const separator = base.includes("?") ? "&" : "?";
  return `${base}${separator}key=${encodeURIComponent(apiKey)}`;
}

const app = express();
app.use(express.static(join(__dirname, "public")));

function resolveAsrProvider(requested) {
  if (!requested) {
    return "gemini_live";
  }
  const raw = String(requested).trim().toLowerCase();
  if (raw === "gcp_stt" || raw === "google_cloud_stt") {
    return "gcp_stt";
  }
  if (raw === "gemini_live" || raw === "gemini") {
    return "gemini_live";
  }
  return raw;
}

function isGcpConfigured() {
  const gcp = resolveGcpSttConfig();
  return hasUsableProjectId(gcp.projectId);
}

function maskSecret(value) {
  if (!value) return "";
  if (value.length <= 8) return "••••••••";
  return `${value.slice(0, 4)}…${value.slice(-4)}`;
}

async function buildConfigResponse(requestedProvider) {
  const provider = resolveAsrProvider(requestedProvider);
  const { apiKey, source } = resolveApiKey();
  const gcp = resolveGcpSttConfig();
  const gcpAuth = await validateGcpCredentials();
  const gcpProjectConfigured = isGcpConfigured();

  return {
    provider,
    source: "env",
    providers: {
      gemini_live: {
        configured: Boolean(apiKey),
        apiKeySource: source || null,
        apiKeyPreview: apiKey ? maskSecret(apiKey) : null,
        defaultModel: DEFAULT_MODEL,
        models: loadModels(),
        envVars: ["GEMINI_API_KEY", "GOOGLE_API_KEY", "ASR_DEMO_DEFAULT_MODEL"],
      },
      gcp_stt: {
        configured: gcpProjectConfigured,
        projectId: hasUsableProjectId(gcp.projectId) ? gcp.projectId : null,
        location: gcp.location,
        model: gcp.model,
        languageCodes: gcp.languageCodes,
        apiEndpoint: gcp.apiEndpoint,
        recognizer: gcp.recognizer,
        hasCredentials: Boolean(gcpAuth.ready),
        authMode: gcpAuth.mode,
        authError: gcpAuth.error || null,
        apiKeyIgnored: Boolean(buildGcpApiKeyIgnored()),
        models: loadSttModels(),
        envVars: [
          "GOOGLE_CLOUD_PROJECT",
          "GOOGLE_APPLICATION_CREDENTIALS",
          "GOOGLE_APPLICATION_CREDENTIALS_JSON",
          "GCP_STT_LOCATION",
          "GCP_STT_MODEL",
          "GCP_STT_LANGUAGE_CODES",
        ],
      },
    },
  };
}

function buildGcpApiKeyIgnored() {
  const raw = (process.env.GCP_API_KEY || "").trim();
  return raw.length >= 4;
}

app.get("/api/config", async (req, res) => {
  res.json(await buildConfigResponse(req.query.provider));
});

app.get("/api/health", async (req, res) => {
  const provider = resolveAsrProvider(req.query.provider);
  if (provider === "gcp_stt") {
    const gcp = resolveGcpSttConfig();
    const gcpAuth = await validateGcpCredentials();
    const gcpProjectConfigured = isGcpConfigured();
    res.json({
      ok: gcpProjectConfigured && Boolean(gcpAuth.ready),
      provider,
      source: "env",
      hasCredentials: Boolean(gcpAuth.ready),
      authMode: gcpAuth.mode,
      authError: gcpAuth.error || null,
      projectId: hasUsableProjectId(gcp.projectId) ? gcp.projectId : null,
      sttLocation: gcp.location,
      sttModel: gcp.model,
      languageCodes: gcp.languageCodes,
      apiEndpoint: gcp.apiEndpoint,
      recognizer: gcp.recognizer,
      defaultModel: gcp.model,
      apiKeyIgnored: Boolean(buildGcpApiKeyIgnored()),
    });
    return;
  }

  const { apiKey, source } = resolveApiKey();
  res.json({
    ok: Boolean(apiKey),
    provider,
    source: "env",
    hasCredentials: Boolean(apiKey),
    apiKeySource: source || null,
    apiKeyPreview: apiKey ? maskSecret(apiKey) : null,
    wsUrl: resolveWsUrl(),
    defaultModel: DEFAULT_MODEL,
  });
});

app.get("/api/models", (req, res) => {
  const provider = resolveAsrProvider(req.query.provider);
  const models = loadModelsForProvider(provider);
  const defaultModel =
    provider === "gcp_stt"
      ? process.env.GCP_STT_MODEL || "chirp_3"
      : DEFAULT_MODEL;
  res.json({ provider, source: "env", models, defaultModel });
});

function loadSttModels() {
  const catalog = JSON.parse(readFileSync(STT_MODELS_PATH, "utf8"));
  const gcp = catalog.google_cloud_stt?.models ?? {};
  return Object.entries(gcp).map(([id, info]) => ({
    id,
    name: info.name ?? id,
    family: info.family ?? "",
    status: info.status ?? "",
    provider: "google_cloud_stt",
    defaultLocation: info.defaults?.locations?.[0] ?? "us",
    languageCodes: info.defaults?.language_codes ?? ["en-US"],
  }));
}

function loadRegistry() {
  return JSON.parse(readFileSync(MODELS_PATH, "utf8"));
}

function loadModels() {
  const gemini = loadRegistry().gemini?.models ?? {};
  return Object.entries(gemini).map(([id, info]) => ({
    id,
    name: info.name ?? id,
    family: info.family ?? "",
    status: info.status ?? "",
    transcription: Boolean(info.capabilities?.transcription),
    defaultVoice: info.defaults?.voice ?? "",
    responseModalities: info.defaults?.response_modalities ?? ["AUDIO"],
  }));
}

function loadModelsForProvider(provider) {
  if (provider === "gcp_stt") {
    return loadSttModels();
  }
  return loadModels();
}

function lookupModelInfo(modelId) {
  return loadRegistry().gemini?.models?.[modelId] ?? null;
}

function buildSetupMessage(model) {
  const info = lookupModelInfo(model);
  const modalities = info?.defaults?.response_modalities ?? ["AUDIO"];
  const generationConfig = {
    responseModalities: modalities,
    temperature: 0.2,
  };

  const voice = info?.defaults?.voice;
  if (voice && modalities.map((m) => m.toUpperCase()).includes("AUDIO")) {
    generationConfig.speechConfig = {
      voiceConfig: {
        prebuiltVoiceConfig: { voiceName: voice },
      },
    };
  }

  const setup = {
    model: model.startsWith("models/") ? model : `models/${model}`,
    generationConfig,
    inputAudioTranscription: {},
    sessionResumption: {},
    realtimeInputConfig: {
      automaticActivityDetection: buildAutomaticActivityDetection(),
    },
  };

  if (STT_SYSTEM_INSTRUCTION) {
    setup.systemInstruction = {
      parts: [{ text: STT_SYSTEM_INSTRUCTION }],
    };
  }

  return { setup };
}

const server = createServer(app);
// Prevent Node from closing long-lived WebSocket connections.
server.timeout = 0;
server.keepAliveTimeout = 0;
server.headersTimeout = 0;

const wss = new WebSocketServer({ server, path: "/ws", clientTracking: true });
// Keep browser ↔ proxy sockets alive through NAT/proxies (common cause of "connection lost").
const CLIENT_PING_MS = Number(process.env.ASR_DEMO_CLIENT_PING_MS || 25000);
const clientPingTimer = setInterval(() => {
  for (const client of wss.clients) {
    if (client.isAlive === false) {
      client.terminate();
      continue;
    }
    client.isAlive = false;
    client.ping();
  }
}, CLIENT_PING_MS);
wss.on("close", () => clearInterval(clientPingTimer));

wss.on("connection", (clientWs, req) => {
  clientWs.isAlive = true;
  clientWs.on("pong", () => {
    clientWs.isAlive = true;
  });

  const url = new URL(req.url, `http://${req.headers.host}`);
  const provider = resolveAsrProvider(url.searchParams.get("provider"));
  const modelParam = url.searchParams.get("model") || "";

  if (provider === "gcp_stt") {
    attachGcpSttProxy(clientWs, modelParam ? { model: modelParam } : {}).catch((err) => {
      console.error("[asr-demo] GCP STT proxy setup failed:", err.message);
      if (clientWs.readyState === WebSocket.OPEN) {
        clientWs.send(JSON.stringify({ type: "error", message: err.message }));
        clientWs.close();
      }
    });
    return;
  }

  const model = modelParam || DEFAULT_MODEL;
  const { apiKey } = resolveApiKey();

  if (!apiKey) {
    clientWs.send(
      JSON.stringify({
        error: "Missing GEMINI_API_KEY or GOOGLE_API_KEY in asr/.env",
      }),
    );
    clientWs.close();
    return;
  }

  let geminiWs;
  let setupComplete = false;
  let resumptionHandle = url.searchParams.get("resumptionHandle") || "";

  const notifyClientClosed = (payload) => {
    if (clientWs.readyState !== WebSocket.OPEN) return;
    clientWs.send(JSON.stringify({ type: "closed", ...payload }));
    // Give the browser a moment to read the close reason before terminating.
    setTimeout(() => {
      if (clientWs.readyState === WebSocket.OPEN) clientWs.close();
    }, 100);
  };

  const connectGemini = () => {
    geminiWs = new WebSocket(buildWsUrl(apiKey));

    geminiWs.on("open", () => {
      const setupMessage = buildSetupMessage(model);
      if (resumptionHandle) {
        setupMessage.setup.sessionResumption = { handle: resumptionHandle };
      }
      geminiWs.send(JSON.stringify(setupMessage));
      clientWs.send(JSON.stringify({ type: "status", message: "Connecting to Gemini Live…" }));
    });

    geminiWs.on("message", (data) => {
      const text = data.toString();
      let parsed;
      try {
        parsed = JSON.parse(text);
      } catch {
        // Gemini Live frames are JSON. Anything unparseable (e.g. stray binary)
        // is dropped so model-generated audio can never reach the browser.
        return;
      }

      if (parsed.error) {
        const message =
          parsed.error.message || parsed.error.status || "Gemini setup error";
        clientWs.send(JSON.stringify({ type: "error", message }));
        return;
      }
      if (parsed.setupComplete != null) {
        setupComplete = true;
        clientWs.send(
          JSON.stringify({
            type: "ready",
            model,
            message: "Session ready — start speaking.",
          }),
        );
      }
      if (parsed.sessionResumptionUpdate?.newHandle) {
        resumptionHandle = parsed.sessionResumptionUpdate.newHandle;
        clientWs.send(
          JSON.stringify({
            type: "resumptionHandle",
            handle: resumptionHandle,
          }),
        );
      }
      if (parsed.goAway?.timeLeft) {
        const seconds = parsed.goAway.timeLeft;
        console.warn(`[asr-demo] Gemini goAway for ${model}: ${seconds}s left on this connection`);
        clientWs.send(
          JSON.stringify({
            type: "goAway",
            timeLeft: seconds,
            message: `Gemini will reconnect this session in ~${seconds}s (10-minute connection limit).`,
          }),
        );
      }

      // Note-taking-only role: surface ONLY the user's input transcription and
      // turn markers. Model-generated output (serverContent.modelTurn audio/text
      // and the model's own outputTranscription) is deliberately NOT forwarded,
      // so a stray spoken or typed reply can never reach the UI.
      const sc = parsed.serverContent;
      if (sc && clientWs.readyState === WebSocket.OPEN) {
        const forward = {};
        if (sc.inputTranscription?.text) {
          forward.inputTranscription = { text: sc.inputTranscription.text };
        }
        if (sc.turnComplete) forward.turnComplete = true;
        if (Object.keys(forward).length > 0) {
          clientWs.send(JSON.stringify({ serverContent: forward }));
        }
      }
    });

    geminiWs.on("error", (err) => {
      console.error("[asr-demo] Gemini WebSocket error:", err.message);
      if (clientWs.readyState === WebSocket.OPEN) {
        clientWs.send(
          JSON.stringify({ type: "error", message: err.message || "Gemini WebSocket error" }),
        );
      }
    });

    geminiWs.on("close", (code, reason) => {
      const reasonText = reason?.toString() || "";
      console.warn(
        `[asr-demo] Gemini closed (${code}) model=${model} setupComplete=${setupComplete}${reasonText ? ` reason=${reasonText}` : ""}`,
      );
      if (clientWs.readyState === WebSocket.OPEN) {
        if (!setupComplete) {
          notifyClientClosed({
            code,
            reason: reasonText,
            message: reasonText
              ? `Gemini setup failed (${code}): ${reasonText}`
              : `Gemini connection closed before setup (${code})`,
            fatal: true,
          });
        } else {
          notifyClientClosed({
            code,
            reason: reasonText,
            resumptionHandle,
            message: reasonText
              ? `Connection lost (${code}): ${reasonText}. Click Start to reconnect${resumptionHandle ? " (session can resume)." : "."}`
              : `Connection lost (${code}). Gemini Live connections reset ~every 10 minutes — click Start to reconnect${resumptionHandle ? " (session can resume)." : "."}`,
            fatal: false,
          });
        }
      }
    });
  };

  clientWs.on("message", (data) => {
    if (!geminiWs || geminiWs.readyState !== WebSocket.OPEN) return;
    if (!setupComplete) return;
    geminiWs.send(data);
  });

  clientWs.on("close", () => {
    if (geminiWs && geminiWs.readyState === WebSocket.OPEN) {
      geminiWs.close();
    }
  });

  connectGemini();
});

server.on("error", (err) => {
  console.error(`Failed to listen on ${HOST}:${PORT}:`, err.message);
  process.exit(1);
});

server.listen(PORT, HOST, () => {
  console.log(`ASR demo listening on http://${HOST}:${PORT}`);
  console.log(`WebSocket: ws://localhost:${PORT}/ws?provider=gemini_live|gcp_stt`);
  console.log("Credentials loaded from asr/.env per frontend provider request only");
  logGcpAuthWarnings();
});
