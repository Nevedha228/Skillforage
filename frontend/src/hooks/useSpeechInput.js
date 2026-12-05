import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { createSpeechController } from "./speechInputController";

// React wrapper. `onText(text)` is called once per finished take with the transcribed words;
// the caller decides how to merge them into the editable answer field (nothing is auto-submitted).
export function useSpeechInput({ onText, lang = "en-US", maxSeconds = 120 } = {}) {
  const [state, setState] = useState("idle");
  const [interim, setInterim] = useState("");
  const [error, setError] = useState(null);
  const onTextRef = useRef(onText);
  onTextRef.current = onText;

  const controller = useMemo(() => {
    const w = typeof window !== "undefined" ? window : {};
    const nav = typeof navigator !== "undefined" ? navigator : {};
    return createSpeechController({
      SpeechRecognitionCtor: w.SpeechRecognition || w.webkitSpeechRecognition || null,
      isSecureContext: w.isSecureContext !== false,
      getUserMedia:
        nav.mediaDevices && nav.mediaDevices.getUserMedia
          ? () => nav.mediaDevices.getUserMedia({ audio: true })
          : null,
      lang,
      maxSeconds,
      onStateChange: (s) => {
        setState(s);
        if (s === "idle") setInterim("");
      },
      onTranscript: ({ finalText, interimText }) => setInterim([finalText, interimText].filter(Boolean).join(" ")),
      onResult: ({ text }) => {
        if (onTextRef.current) onTextRef.current(text); // keep any notice (e.g. timeout) that was raised
      },
      onError: (e) => setError(e),
    });
  }, [lang, maxSeconds]);

  useEffect(() => () => controller.abort(), [controller]);

  const start = useCallback(() => {
    setError(null);
    return controller.start();
  }, [controller]);
  const stop = useCallback(() => controller.stop(), [controller]);
  const toggle = useCallback(() => (controller.state === "idle" ? start() : stop()), [controller, start, stop]);
  const clearError = useCallback(() => setError(null), []);

  return {
    supported: controller.supported,
    state, // idle | requesting | listening | stopping
    listening: state === "listening",
    busy: state !== "idle",
    interim,
    error,
    start,
    stop,
    toggle,
    clearError,
  };
}
