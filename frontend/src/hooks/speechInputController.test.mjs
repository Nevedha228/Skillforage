import test from "node:test";
import assert from "node:assert/strict";
import { createSpeechController, mapGetUserMediaError } from "./speechInputController.js";

// Fake that follows the real API's event order: start() -> onstart; stop() -> final result? -> onend.
class FakeRecognition {
  static last = null;
  static startThrows = null;
  constructor() { FakeRecognition.last = this; this.started = false; }
  start() {
    if (FakeRecognition.startThrows) throw FakeRecognition.startThrows;
    this.started = true;
  }
  stop() { this.stopped = true; queueMicrotask(() => this.onend && this.onend()); }
  abort() { this.aborted = true; queueMicrotask(() => { this.onerror && this.onerror({ error: "aborted" }); this.onend && this.onend(); }); }
  // helpers used by tests
  emitStart() { this.onstart && this.onstart(); }
  emitResults(list, resultIndex = 0) {
    const results = list.map(([transcript, isFinal]) => Object.assign([{ transcript }], { isFinal }));
    this.onresult && this.onresult({ resultIndex, results });
  }
  emitError(error) { this.onerror && this.onerror({ error }); }
  emitEnd() { this.onend && this.onend(); }
}

function setup(extra = {}) {
  FakeRecognition.last = null;
  FakeRecognition.startThrows = null;
  const log = { states: [], errors: [], results: [], transcripts: [], timers: [] };
  const ctl = createSpeechController({
    SpeechRecognitionCtor: FakeRecognition,
    onStateChange: (s) => log.states.push(s),
    onError: (e) => log.errors.push(e),
    onResult: (r) => log.results.push(r.text),
    onTranscript: (t) => log.transcripts.push(t),
    setTimeoutFn: (fn, ms) => { log.timers.push({ fn, ms }); return log.timers.length; },
    clearTimeoutFn: () => {},
    ...extra,
  });
  return { ctl, log };
}
const tick = () => new Promise((r) => setTimeout(r, 0));

test("unsupported browser reports a clear error and never claims to listen", async () => {
  const { ctl, log } = setup({ SpeechRecognitionCtor: null });
  assert.equal(ctl.supported, false);
  assert.equal(await ctl.start(), false);
  assert.equal(log.errors[0].code, "unsupported");
  assert.deepEqual(log.states, []);
});

test("insecure context is reported (SpeechRecognition needs https/localhost)", async () => {
  const { ctl, log } = setup({ isSecureContext: false });
  await ctl.start();
  assert.equal(log.errors[0].code, "insecure");
  assert.equal(FakeRecognition.last, null);
});

test("is NOT 'listening' until the browser fires onstart", async () => {
  const { ctl, log } = setup();
  await ctl.start();
  assert.equal(ctl.state, "requesting");
  assert.ok(!log.states.includes("listening"));
  FakeRecognition.last.emitStart();
  assert.equal(ctl.state, "listening");
});

test("happy path accumulates multiple phrases and delivers editable text once on stop", async () => {
  const { ctl, log } = setup();
  await ctl.start();
  const r = FakeRecognition.last;
  assert.equal(r.continuous, true);
  assert.equal(r.interimResults, true);
  r.emitStart();
  r.emitResults([["hello", false]]);
  assert.deepEqual(log.transcripts.at(-1), { finalText: "", interimText: "hello" });
  r.emitResults([["hello world", true]]);
  r.emitResults([["hello world", true], ["this is", false]], 1);
  assert.deepEqual(log.transcripts.at(-1), { finalText: "hello world", interimText: "this is" });
  r.emitResults([["hello world", true], ["this is a test", true]], 1);
  ctl.stop();
  await tick();
  assert.deepEqual(log.results, ["hello world this is a test"]);
  assert.equal(log.errors.length, 0);
  assert.equal(ctl.state, "idle");
});

test("words heard but not finalised before stop are still delivered", async () => {
  const { ctl, log } = setup();
  await ctl.start();
  FakeRecognition.last.emitStart();
  FakeRecognition.last.emitResults([["only interim", false]]);
  ctl.stop();
  await tick();
  assert.deepEqual(log.results, ["only interim"]);
});

test("ending with nothing heard is 'no speech', never an empty answer", async () => {
  const { ctl, log } = setup();
  await ctl.start();
  FakeRecognition.last.emitStart();
  FakeRecognition.last.emitEnd();
  assert.deepEqual(log.results, []);
  assert.equal(log.errors.length, 1);
  assert.equal(log.errors[0].code, "no-speech");
});

test("browser error codes map to specific messages and are not double-reported", async () => {
  const cases = [
    ["not-allowed", "permission-denied"],
    ["service-not-allowed", "permission-denied"],
    ["audio-capture", "no-microphone"],
    ["network", "network"],
    ["no-speech", "no-speech"],
    ["language-not-supported", "language-not-supported"],
    ["something-new", "unknown"],
  ];
  for (const [raw, expected] of cases) {
    const { ctl, log } = setup();
    await ctl.start();
    FakeRecognition.last.emitStart();
    FakeRecognition.last.emitError(raw);
    FakeRecognition.last.emitEnd();
    assert.equal(log.errors.length, 1, `${raw} reported once`);
    assert.equal(log.errors[0].code, expected, raw);
    assert.ok(log.errors[0].message.length > 20);
    assert.deepEqual(log.results, []);
    assert.equal(ctl.state, "idle");
  }
});

test("start() throwing (e.g. InvalidStateError) resets state and reports start-failed", async () => {
  const { ctl, log } = setup();
  FakeRecognition.startThrows = Object.assign(new Error("already started"), { name: "InvalidStateError" });
  assert.equal(await ctl.start(), false);
  assert.equal(ctl.state, "idle");
  assert.equal(log.errors[0].code, "start-failed");
});

test("double start while active is ignored (no second recognition session)", async () => {
  const { ctl } = setup();
  await ctl.start();
  const first = FakeRecognition.last;
  assert.equal(await ctl.start(), false);
  assert.equal(FakeRecognition.last, first);
});

test("maximum duration stops recording, keeps the text, and tells the user why", async () => {
  const { ctl, log } = setup({ maxSeconds: 5 });
  await ctl.start();
  FakeRecognition.last.emitStart();
  FakeRecognition.last.emitResults([["a long answer", true]]);
  const timer = log.timers.at(-1);
  assert.equal(timer.ms, 5000);
  timer.fn();
  await tick();
  assert.equal(log.errors[0].code, "timeout");
  assert.deepEqual(log.results, ["a long answer"]);
});

test("abort discards everything silently (no error, no text)", async () => {
  const { ctl, log } = setup();
  await ctl.start();
  FakeRecognition.last.emitStart();
  FakeRecognition.last.emitResults([["secret", true]]);
  ctl.abort();
  await tick();
  assert.deepEqual(log.results, []);
  assert.deepEqual(log.errors, []);
  assert.equal(ctl.state, "idle");
});

test("pre-flight: denied permission / missing device are distinguished and recognition is never started", async () => {
  for (const [name, code] of [["NotAllowedError", "permission-denied"], ["NotFoundError", "no-microphone"], ["NotReadableError", "mic-busy"]]) {
    const { ctl, log } = setup({ getUserMedia: async () => { throw Object.assign(new Error(name), { name }); } });
    assert.equal(await ctl.start(), false);
    assert.equal(log.errors[0].code, code);
    assert.equal(FakeRecognition.last, null);
    assert.equal(ctl.state, "idle");
  }
});

test("pre-flight releases the probe stream tracks", async () => {
  let stopped = 0;
  const stream = { getTracks: () => [{ stop: () => { stopped += 1; } }, { stop: () => { stopped += 1; } }] };
  const { ctl } = setup({ getUserMedia: async () => stream });
  await ctl.start();
  assert.equal(stopped, 2);
  assert.ok(FakeRecognition.last.started);
});

test("cancelling while the permission prompt is open prevents a late start", async () => {
  let release;
  const gate = new Promise((r) => { release = r; });
  const { ctl, log } = setup({ getUserMedia: async () => { await gate; return null; } });
  const p = ctl.start();
  assert.equal(ctl.state, "requesting");
  ctl.stop(); // user clicks the mic again
  release();
  await p;
  assert.equal(ctl.state, "idle");
  assert.equal(FakeRecognition.last, null);
  assert.deepEqual(log.errors, []);
});

test("mapGetUserMediaError covers common names", () => {
  assert.equal(mapGetUserMediaError({ name: "NotAllowedError" }), "permission-denied");
  assert.equal(mapGetUserMediaError({ name: "NotFoundError" }), "no-microphone");
  assert.equal(mapGetUserMediaError({ name: "NotReadableError" }), "mic-busy");
  assert.equal(mapGetUserMediaError(null), "unknown");
});
