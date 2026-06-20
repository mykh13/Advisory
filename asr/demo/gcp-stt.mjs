import { existsSync } from "node:fs";
import { createRequire } from "node:module";
import speech from "@google-cloud/speech";

const require = createRequire(import.meta.url);

const PLACEHOLDER_PROJECT_IDS = new Set([
  "your-gcp-project-id",
  "[your-project-id]",
]);

const PLACEHOLDER_KEYS = new Set([
  "changeme",
  "placeholder",
  "your_api_key",
  "your-gemini-api-key-here",
]);

function loadGoogleAuthClass() {
  try {
    const modulePath = require.resolve("google-auth-library", {
      paths: [require.resolve("@google-cloud/speech")],
    });
    return require(modulePath).GoogleAuth;
  } catch {
    return null;
  }
}

let cachedAuthValidation = null;
let cachedAuthValidationAt = 0;
const AUTH_CACHE_MS = 30_000;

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

function hasUsableProjectId(value) {
  if (!value || typeof value !== "string") return false;
  const cleaned = value.trim();
  if (cleaned.length < 3) return false;
  return !PLACEHOLDER_PROJECT_IDS.has(cleaned.toLowerCase());
}

function hasUsableSecret(value) {
  if (!value || typeof value !== "string") return false;
  const cleaned = value.trim();
  if (cleaned.length < 4) return false;
  return !PLACEHOLDER_KEYS.has(cleaned.toLowerCase());
}

function buildGcpApiKeyWarning() {
  if (!hasUsableSecret(process.env.GCP_API_KEY)) return null;
  return (
    "GCP_API_KEY is set in asr/.env but @google-cloud/speech does not support API keys. " +
    "Use GOOGLE_APPLICATION_CREDENTIALS (service account JSON path), " +
    "GOOGLE_APPLICATION_CREDENTIALS_JSON, or Application Default Credentials " +
    "(gcloud auth application-default login)."
  );
}

/** Resolve GCP auth mode from asr/.env (sync). ADC readiness requires validateGcpCredentials(). */
export function resolveGcpAuth() {
  const credentialsJsonRaw = (process.env.GOOGLE_APPLICATION_CREDENTIALS_JSON || "").trim();
  const credentialsPath = (process.env.GOOGLE_APPLICATION_CREDENTIALS || "").trim();
  const warnings = [];
  const apiKeyWarning = buildGcpApiKeyWarning();
  if (apiKeyWarning) warnings.push(apiKeyWarning);

  if (credentialsJsonRaw) {
    try {
      const parsed = JSON.parse(credentialsJsonRaw);
      if (!parsed || typeof parsed !== "object") {
        return {
          mode: "json",
          ready: false,
          error: "GOOGLE_APPLICATION_CREDENTIALS_JSON must be a JSON object.",
          warnings,
        };
      }
      return { mode: "json", ready: true, warnings };
    } catch (err) {
      return {
        mode: "json",
        ready: false,
        error: `Invalid GOOGLE_APPLICATION_CREDENTIALS_JSON in asr/.env: ${err.message}`,
        warnings,
      };
    }
  }

  if (credentialsPath) {
    if (!existsSync(credentialsPath)) {
      return {
        mode: "file",
        ready: false,
        error:
          `GOOGLE_APPLICATION_CREDENTIALS file not found: ${credentialsPath}. ` +
          "Set a valid path in asr/.env or run: gcloud auth application-default login",
        warnings,
      };
    }
    return { mode: "file", ready: true, warnings };
  }

  return { mode: "adc", ready: null, warnings };
}

/** Validate credentials including ADC preflight (async). */
export async function validateGcpCredentials({ useCache = true } = {}) {
  const sync = resolveGcpAuth();
  if (sync.error) return { ...sync, ready: false };
  if (sync.mode === "json" || sync.mode === "file") return { ...sync, ready: true };

  const now = Date.now();
  if (useCache && cachedAuthValidation && now - cachedAuthValidationAt < AUTH_CACHE_MS) {
    return cachedAuthValidation;
  }

  try {
    const GoogleAuth = loadGoogleAuthClass();
    if (!GoogleAuth) {
      throw new Error("google-auth-library is unavailable");
    }
    const auth = new GoogleAuth({
      scopes: "https://www.googleapis.com/auth/cloud-platform",
    });
    await auth.getClient();
    const result = { ...sync, ready: true };
    cachedAuthValidation = result;
    cachedAuthValidationAt = now;
    return result;
  } catch (err) {
    const result = {
      ...sync,
      ready: false,
      error:
        "No GCP credentials available for Cloud Speech-to-Text. " +
        "Set GOOGLE_APPLICATION_CREDENTIALS to a service account JSON path in asr/.env, " +
        "set GOOGLE_APPLICATION_CREDENTIALS_JSON, or run: gcloud auth application-default login",
      adcError: err.message,
    };
    cachedAuthValidation = result;
    cachedAuthValidationAt = now;
    return result;
  }
}

export function logGcpAuthWarnings() {
  const auth = resolveGcpAuth();
  for (const warning of auth.warnings) {
    console.warn(`[asr-demo] ${warning}`);
  }
  if (auth.error) {
    console.warn(`[asr-demo] GCP auth: ${auth.error}`);
  }
}

/** Load GCP STT settings from asr/.env only. Optional `model` override from frontend query. */
export function resolveGcpSttConfig(overrides = {}) {
  const projectId = (
    process.env.GOOGLE_CLOUD_PROJECT ||
    process.env.GCP_PROJECT_ID ||
    ""
  ).trim();
  const location = (process.env.GCP_STT_LOCATION || "us").trim();
  const model = (overrides.model || process.env.GCP_STT_MODEL || "chirp_3").trim();
  const languageRaw = process.env.GCP_STT_LANGUAGE_CODES || "en-US";
  const languageCodes = languageRaw
    .split(",")
    .map((code) => code.trim())
    .filter(Boolean);
  const recognizerId = (process.env.GCP_STT_RECOGNIZER || "_").trim();
  const apiEndpointOverride = (process.env.GCP_STT_API_ENDPOINT || "").trim();
  const apiEndpoint =
    apiEndpointOverride ||
    (location === "global" ? "speech.googleapis.com" : `${location}-speech.googleapis.com`);
  const recognizer = recognizerId.startsWith("projects/")
    ? recognizerId
    : `projects/${projectId}/locations/${location}/recognizers/${recognizerId}`;

  return {
    projectId,
    location,
    model,
    languageCodes,
    recognizer,
    apiEndpoint,
    sampleRateHz: parseEnvInt("GCP_STT_SAMPLE_RATE_HZ", 16000),
    encoding: (process.env.GCP_STT_AUDIO_ENCODING || "LINEAR16").trim().toUpperCase(),
    interimResults: parseEnvBool("GCP_STT_INTERIM_RESULTS", true),
    enableAutomaticPunctuation: parseEnvBool("GCP_STT_ENABLE_AUTOMATIC_PUNCTUATION", true),
    enableSpokenPunctuation: parseEnvBool("GCP_STT_ENABLE_SPOKEN_PUNCTUATION", false),
    enableDenoiser: parseEnvBool("GCP_STT_ENABLE_DENOISER", false),
    denoiserSnrThreshold: Number(process.env.GCP_STT_DENOISER_SNR_THRESHOLD || 20),
    credentialsJson: (process.env.GOOGLE_APPLICATION_CREDENTIALS_JSON || "").trim(),
  };
}

export function isGcpSttConfigured() {
  return hasUsableProjectId(resolveGcpSttConfig().projectId);
}

function buildSpeechClient(config) {
  const clientOptions = { apiEndpoint: config.apiEndpoint };
  if (config.credentialsJson) {
    try {
      clientOptions.credentials = JSON.parse(config.credentialsJson);
      clientOptions.projectId = config.projectId;
    } catch (err) {
      throw new Error(`Invalid GOOGLE_APPLICATION_CREDENTIALS_JSON in asr/.env: ${err.message}`);
    }
  }
  return new speech.v2.SpeechClient(clientOptions);
}

function sendAuthFailure(clientWs, auth) {
  const message =
    auth.error ||
    "GCP credentials are not configured for Cloud Speech-to-Text.";
  clientWs.send(JSON.stringify({ type: "error", message }));
  clientWs.close();
}

export async function attachGcpSttProxy(clientWs, overrides = {}) {
  const config = resolveGcpSttConfig(overrides);
  if (!hasUsableProjectId(config.projectId)) {
    clientWs.send(
      JSON.stringify({
        type: "error",
        message: "Missing GOOGLE_CLOUD_PROJECT in asr/.env for Cloud Speech-to-Text.",
      }),
    );
    clientWs.close();
    return { close: () => {} };
  }

  const auth = await validateGcpCredentials();
  for (const warning of auth.warnings) {
    console.warn(`[asr-demo] ${warning}`);
  }
  if (!auth.ready) {
    sendAuthFailure(clientWs, auth);
    return { close: () => {} };
  }

  let speechClient;
  try {
    speechClient = buildSpeechClient(config);
  } catch (err) {
    clientWs.send(JSON.stringify({ type: "error", message: err.message }));
    clientWs.close();
    return { close: () => {} };
  }

  let recognizeStream = null;
  let closed = false;

  const recognitionConfig = {
    explicitDecodingConfig: {
      encoding: config.encoding,
      sampleRateHertz: config.sampleRateHz,
      audioChannelCount: 1,
    },
    languageCodes: config.languageCodes,
    model: config.model,
    features: {
      enableAutomaticPunctuation: config.enableAutomaticPunctuation,
      enableSpokenPunctuation: config.enableSpokenPunctuation,
    },
  };

  if (config.enableDenoiser) {
    recognitionConfig.denoiserConfig = {
      denoiseAudio: true,
      snrThreshold: config.denoiserSnrThreshold,
    };
  }

  const startStream = () => {
    recognizeStream = speechClient.streamingRecognize();
    recognizeStream.write({
      recognizer: config.recognizer,
      streamingConfig: {
        config: recognitionConfig,
        streamingFeatures: {
          interimResults: config.interimResults,
        },
      },
    });

    recognizeStream.on("data", (response) => {
      if (clientWs.readyState !== clientWs.OPEN) return;
      for (const result of response.results || []) {
        const text = result.alternatives?.[0]?.transcript || "";
        if (!text) continue;
        clientWs.send(
          JSON.stringify({
            serverContent: {
              inputTranscription: { text },
              turnComplete: Boolean(result.isFinal),
            },
          }),
        );
      }
    });

    recognizeStream.on("error", (err) => {
      console.error("[asr-demo] GCP STT stream error:", err.message);
      if (clientWs.readyState === clientWs.OPEN) {
        clientWs.send(JSON.stringify({ type: "error", message: err.message }));
        clientWs.send(
          JSON.stringify({
            type: "closed",
            code: 1011,
            message: `Cloud Speech-to-Text error: ${err.message}`,
            fatal: true,
          }),
        );
        setTimeout(() => clientWs.close(), 100);
      }
    });

    recognizeStream.on("end", () => {
      if (closed || clientWs.readyState !== clientWs.OPEN) return;
      clientWs.send(
        JSON.stringify({
          type: "closed",
          code: 1000,
          message:
            "Cloud Speech-to-Text stream ended (GCP limits streaming to ~5 minutes per connection). Click Start to reconnect.",
          fatal: false,
        }),
      );
      setTimeout(() => clientWs.close(), 100);
    });
  };

  startStream();
  clientWs.send(
    JSON.stringify({
      type: "ready",
      model: config.model,
      provider: "google_cloud_stt",
      message: `Cloud Speech-to-Text ready (${config.model}, ${config.location}).`,
    }),
  );

  clientWs.on("message", (data) => {
    if (!recognizeStream || closed) return;
    try {
      const parsed = JSON.parse(data.toString());
      const audioB64 = parsed.realtimeInput?.audio?.data;
      if (audioB64) {
        recognizeStream.write({ audio: Buffer.from(audioB64, "base64") });
      }
      if (parsed.realtimeInput?.audioStreamEnd) {
        recognizeStream.end();
      }
    } catch {
      // ignore malformed client payloads
    }
  });

  const close = () => {
    closed = true;
    if (recognizeStream && !recognizeStream.destroyed) {
      recognizeStream.end();
      recognizeStream.removeAllListeners();
    }
  };

  clientWs.on("close", close);

  return { close };
}
