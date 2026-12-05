// Framework-free controller around the browser Web Speech API (SpeechRecognition).
//
// Design rules (these map to the reported microphone bug):
//  * Never claim "listening" until the browser fires `start` (permission may still be pending).
//  * Every failure is surfaced with a specific, human-readable message. Nothing is swallowed.
//  * Transcript is accumulated across results (final + interim) instead of being overwritten.
//  * A new recognition instance is created per session so stale state never leaks between takes.
//  * An empty result is reported as "no speech detected", never delivered as an empty answer.

export const SPEECH_ERRORS = {
  unsupported: "Speech recognition is not supported in this browser. Use Chrome or Edge, or type your answer.",
  insecure: "The microphone only works on HTTPS or http://localhost. Open the app from a secure address.",
  "permission-denied": "Microphone permission was denied. Allow microphone access in the browser's site settings, then try again.",
  "no-microphone": "No microphone was found. Connect one (or check it is not in use by another app) and try again.",
  "mic-busy": "The microphone could not be opened. Close other apps using it and try again.",
  "no-speech": "No speech was detected. Check your microphone and speak after the red indicator appears.",
  network: "Speech recognition needs an internet connection (the browser sends audio to its speech service). Check your connection and try again.",
  "service-unavailable": "The browser's speech service is not available right now. You can type your answer instead.",
  "language-not-supported": "The selected speech language is not supported by this browser.",
  timeout: "Recording stopped automatically after the maximum duration. Review the text below and continue if needed.",
  "start-failed": "The microphone could not be started. Wait a moment and try again.",
  unknown: "Speech recognition failed unexpectedly. You can type your answer instead.",
};

const RECOGNITION_ERROR_MAP = {
  "not-allowed": "permission-denied",
  "service-not-allowed": "permission-denied",
  "audio-capture": "no-microphone",
  "no-speech": "no-speech",
  network: "network",
  "language-not-supported": "language-not-supported",
  "bad-grammar": "unknown",
};

export function mapGetUserMediaError(err) {
  const name = err && err.name;
  if (name === "NotAllowedError" || name === "SecurityError" || name === "PermissionDeniedError") return "permission-denied";
  if (name === "NotFoundError" || name === "DevicesNotFoundError" || name === "OverconstrainedError") return "no-microphone";
  if (name === "NotReadableError" || name === "TrackStartError" || name === "AbortError") return "mic-busy";
  return "unknown";
}

export function createSpeechController(options = {}) {
  const {
    SpeechRecognitionCtor = null,
    isSecureContext = true,
    getUserMedia = null, // optional async () => MediaStream; used as a permission/device pre-flight
    lang = "en-US",
    maxSeconds = 120,
    setTimeoutFn = (...a) => setTimeout(...a),
    clearTimeoutFn = (...a) => clearTimeout(...a),
    onStateChange = () => {},
    onTranscript = () => {}, // ({ finalText, interimText }) while listening
    onResult = () => {}, // ({ text }) once, when a take ends with usable text
    onError = () => {}, // ({ code, message })
  } = options;

  let state = "idle"; // idle | requesting | listening | stopping
  let recognition = null;
  let finalText = "";
  let interimText = "";
  let sessionHadError = false;
  let aborted = false;
  let maxTimer = null;
  let sessionId = 0;

  const supported = Boolean(SpeechRecognitionCtor);

  function setState(next) {
    if (state !== next) {
      state = next;
      onStateChange(state);
    }
  }

  function fail(code) {
    sessionHadError = true;
    onError({ code, message: SPEECH_ERRORS[code] || SPEECH_ERRORS.unknown });
  }

  function clearMax() {
    if (maxTimer !== null) {
      clearTimeoutFn(maxTimer);
      maxTimer = null;
    }
  }

  function join(a, b) {
    const x = (a || "").trim();
    const y = (b || "").trim();
    return x && y ? `${x} ${y}` : x || y;
  }

  async function start() {
    if (state !== "idle") return false; // ignore double clicks while a take is active
    if (!supported) {
      fail("unsupported");
      return false;
    }
    if (!isSecureContext) {
      fail("insecure");
      return false;
    }

    const mySession = ++sessionId;
    finalText = "";
    interimText = "";
    sessionHadError = false;
    aborted = false;
    setState("requesting");

    if (getUserMedia) {
      try {
        const stream = await getUserMedia();
        if (stream && typeof stream.getTracks === "function") stream.getTracks().forEach((t) => t.stop());
      } catch (err) {
        if (mySession === sessionId) {
          setState("idle");
          fail(mapGetUserMediaError(err));
        }
        return false;
      }
      if (mySession !== sessionId || aborted) return false; // user cancelled while the prompt was open
    }

    let rec;
    try {
      rec = new SpeechRecognitionCtor();
      rec.lang = lang;
      rec.continuous = true; // keep listening through pauses instead of ending after the first phrase
      rec.interimResults = true;
      rec.maxAlternatives = 1;
    } catch {
      setState("idle");
      fail("unsupported");
      return false;
    }
    recognition = rec;

    rec.onstart = () => {
      if (recognition !== rec) return;
      setState("listening");
      clearMax();
      maxTimer = setTimeoutFn(() => {
        if (recognition === rec && state === "listening") {
          fail("timeout");
          stop();
        }
      }, maxSeconds * 1000);
    };

    rec.onresult = (event) => {
      if (recognition !== rec) return;
      let interim = "";
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const res = event.results[i];
        const piece = res[0] && res[0].transcript ? res[0].transcript : "";
        if (res.isFinal) finalText = join(finalText, piece);
        else interim = join(interim, piece);
      }
      interimText = interim;
      onTranscript({ finalText, interimText });
    };

    rec.onerror = (event) => {
      if (recognition !== rec) return;
      const raw = event && event.error;
      if (raw === "aborted" && aborted) return; // our own abort(), not a failure
      fail(RECOGNITION_ERROR_MAP[raw] || (raw === "aborted" ? "service-unavailable" : "unknown"));
    };

    rec.onend = () => {
      if (recognition !== rec) return;
      clearMax();
      recognition = null;
      const text = join(finalText, interimText); // words heard but not yet finalised still count
      const wasAborted = aborted;
      finalText = "";
      interimText = "";
      setState("idle");
      if (wasAborted) return;
      if (text) {
        onResult({ text });
      } else if (!sessionHadError) {
        fail("no-speech"); // ended with nothing heard: never deliver an empty "answer"
      }
    };

    try {
      rec.start();
    } catch {
      recognition = null;
      setState("idle");
      fail("start-failed");
      return false;
    }
    return true;
  }

  function stop() {
    if (state === "requesting") {
      abort(); // cancelled while the browser permission prompt is still open
      return;
    }
    if (!recognition || state === "idle") return;
    setState("stopping");
    try {
      recognition.stop(); // the browser delivers the final result, then onend
    } catch {
      /* onend will not fire; fall through to forced reset */
      const text = join(finalText, interimText);
      recognition = null;
      clearMax();
      setState("idle");
      if (text) onResult({ text });
    }
  }

  function abort() {
    sessionId += 1; // invalidates a pending permission prompt too
    aborted = true;
    clearMax();
    if (recognition) {
      try {
        recognition.abort();
      } catch {
        /* ignore */
      }
      recognition = null;
    }
    finalText = "";
    interimText = "";
    setState("idle");
  }

  return { start, stop, abort, get state() { return state; }, supported };
}
